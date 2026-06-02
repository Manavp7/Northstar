"""Engine #3 - the Distillation Factory service.

Takes a registered, gated teacher model and produces a smaller edge "student"
via knowledge distillation. The student only ships if it clears the retention
gate (it must keep >= min_retention of the teacher's recall) — the same
eval-as-gate discipline as Engine #1, applied to compression.

Mock backend: deterministic, seeded student metrics so the loop is demoable and
testable on a laptop. Real backend would run an actual distillation job on the
calibration set against the teacher's logits.
"""
from __future__ import annotations

import uuid
from functools import lru_cache

from distill.schemas import PROFILES, DistillReport, DistillRequest
from libs.modeladapters.base import seeded_rng
from libs.rbac_audit import get_audit_chain
from libs.registry import get_registry
from libs.schemas.model import ModelArtifact, ModelCard
from libs.telemetry import DISTILL_RUNS, get_logger, get_meter

log = get_logger("distill")


class DistillService:
    def __init__(self) -> None:
        self.registry = get_registry()
        self.audit = get_audit_chain()
        self.meter = get_meter()
        self._reports: dict[str, DistillReport] = {}
        self._students: dict[str, ModelArtifact] = {}

    def _teacher_recall(self, teacher: ModelArtifact) -> float:
        """Read the teacher's gated recall from its eval report if we can, else
        fall back to a conservative production baseline."""
        try:
            from factory.store import get_store

            if teacher.eval_report_id:
                return get_store().get_report(teacher.eval_report_id).recall
        except Exception:
            pass
        return 0.99

    def distill(self, req: DistillRequest) -> DistillReport:
        name, _, ver = req.teacher_ref.partition(":")
        teacher = self.registry.get(name, int(ver) if ver else None)

        spec = PROFILES[req.profile]
        teacher_recall = self._teacher_recall(teacher)

        # Deterministic student metrics keyed on the teacher + profile.
        rng = seeded_rng(teacher.ref, req.profile.value)
        retention = round(spec.base_retention + float(rng.uniform(-0.01, 0.012)), 4)
        student_recall = round(teacher_recall * retention, 4)
        latency_speedup = round(spec.target_speedup * float(rng.uniform(0.92, 1.08)), 2)
        student_params_m = round(req.teacher_params_m * spec.size_ratio, 1)

        reasons: list[str] = []
        if retention < spec.min_retention:
            reasons.append(f"retention {retention:.3f} < {spec.min_retention}")
        passed = not reasons

        student_name = f"{teacher.name}-{req.profile.value}"
        report_id = uuid.uuid4().hex[:12]
        report = DistillReport(
            id=report_id,
            tenant_id=req.tenant_id,
            teacher_ref=teacher.ref,
            student_ref=f"{student_name}:candidate",
            profile=req.profile,
            teacher_recall=teacher_recall,
            student_recall=student_recall,
            retention=retention,
            min_retention=spec.min_retention,
            latency_speedup=latency_speedup,
            size_ratio=spec.size_ratio,
            teacher_params_m=req.teacher_params_m,
            student_params_m=student_params_m,
            passed=passed,
            reasons=reasons,
        )

        if passed:
            student = ModelArtifact(
                name=student_name,
                tenant_id=req.tenant_id,
                vertical=teacher.vertical,
                trained_on_dataset_id=req.calibration_dataset_id or teacher.trained_on_dataset_id,
                eval_report_id=teacher.eval_report_id,
                card=ModelCard(
                    intended_use=f"Edge ({req.profile.value}) distilled from {teacher.ref}",
                    training_data=f"distilled from teacher {teacher.ref}",
                    eval_summary=(
                        f"recall={student_recall:.4f} (retention={retention:.3f}), "
                        f"speedup={latency_speedup}x, size={spec.size_ratio:.0%} of teacher"
                    ),
                    readiness_passed=True,
                    synthetic_to_real_ratio="distilled",
                    limitations="Edge student; revalidate on the device's real distribution.",
                ),
            )
            from security.supplychain import sign_artifact

            sign_artifact(student)
            self.registry.register(student, gate_passed=True)
            report.student_ref = student.ref
            self._students[student.ref] = student
            self.meter.add_gpu_hours(req.tenant_id, round(req.teacher_params_m / 1000.0, 3))
            self.audit.record(
                tenant_id=req.tenant_id, action="distill.register", resource=student.ref,
                detail={"teacher": teacher.ref, "profile": req.profile.value,
                        "retention": retention, "speedup": latency_speedup, "signed": bool(student.signature)},
            )
            log.info("distilled", teacher=teacher.ref, student=student.ref, retention=retention)
            DISTILL_RUNS.labels(result="pass").inc()
        else:
            self.audit.record(
                tenant_id=req.tenant_id, action="distill.gate_blocked", resource=report.student_ref,
                detail={"teacher": teacher.ref, "reasons": reasons},
            )
            DISTILL_RUNS.labels(result="blocked").inc()

        self._reports[report_id] = report
        return report

    def get_report(self, report_id: str) -> DistillReport:
        return self._reports[report_id]

    def list_reports(self, tenant_id: str | None = None) -> list[DistillReport]:
        out = list(self._reports.values())
        if tenant_id:
            out = [r for r in out if r.tenant_id == tenant_id]
        return out

    def list_students(self, tenant_id: str | None = None) -> list[ModelArtifact]:
        out = list(self._students.values())
        if tenant_id:
            out = [a for a in out if a.tenant_id == tenant_id]
        return out


@lru_cache
def get_distill_service() -> DistillService:
    return DistillService()
