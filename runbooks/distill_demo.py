"""Distillation demo: Engine #3 end to end, in one process.

Proves the Distillation Factory works on a laptop today (MODE=mock) and on a
rented GPU later (MODE=real) with no code changes:

    make distill                      # mock
    NORTHSTAR_MODE=real make distill  # real distillation job

Steps:
  1. Curate a seed set and run Engine #1 to register a gated teacher model.
  2. Promote the teacher to production (the model the line currently serves).
  3. Distill it into edge students across all three size profiles.
  4. Each student must clear the retention gate, be signed + registered.
  5. The Brain resolves + serves the distilled student by profile (the edge
     deployment path), falling back to the teacher when no student exists.
  6. Verify the immutable audit chain captured every distill event.

Exit code is non-zero if any invariant fails, so CI can gate on it too.
"""
from __future__ import annotations

import sys

from brain.service import get_brain_service
from distill import PROFILES, DistillRequest, SizeProfile, get_distill_service
from factory.service import FactoryService
from libs.config import get_settings
from libs.rbac_audit import get_audit_chain
from libs.schemas.generation import GenerationRequest
from libs.schemas.model import ModelStage
from security.supplychain import verify_artifact

TENANT = "acme-weld"
TEACHER = "weld-qc-detector"


def section(n: int, title: str) -> None:
    print(f"\n[{n}] {title}")


def main() -> int:
    s = get_settings()
    print(f"=== Distillation Factory (Engine #3)  (mode={s.mode.value}) ===")
    factory = FactoryService()
    distiller = get_distill_service()
    brain = get_brain_service()

    section(1, "Train + register a gated teacher (Engine #1)")
    seed = factory.create_seed_dataset(
        TENANT, "weld-seed-distill",
        [{"uri": f"mem://seed/{i}.png", "defect": i % 3 == 0} for i in range(18)],
    )
    job = factory.run_job(factory.submit_job(GenerationRequest(
        tenant_id=TENANT, seed_dataset_id=seed.id, n_samples=200, quality="2b",
        transfer_variations=["lighting", "weather", "wear"], seed=7,
    )).id)
    if job.status.value != "succeeded":
        print(f"    FAIL: teacher job {job.status.value}: {job.error}")
        return 1
    teacher = factory.registry.get(TEACHER)
    print(f"    teacher {teacher.ref}  signed={bool(teacher.signature)}  nim_uri={teacher.nim_uri}")

    section(2, "Promote teacher -> production")
    factory.promote(TEACHER, teacher.version, ModelStage.production, TENANT)

    section(3, "Distill across all edge profiles (retention-gated)")
    reports = []
    for profile in (SizeProfile.edge_nano, SizeProfile.edge_small, SizeProfile.edge_balanced):
        rep = distiller.distill(DistillRequest(tenant_id=TENANT, teacher_ref=TEACHER, profile=profile))
        reports.append(rep)
        spec = PROFILES[profile]
        verdict = "PASS" if rep.passed else "FAIL " + str(rep.reasons)
        print(f"    {profile.value:14s} retention={rep.retention:.3f} (>= {spec.min_retention}) "
              f"recall={rep.student_recall:.3f} speedup={rep.latency_speedup}x "
              f"size={rep.size_ratio:.0%} -> {rep.student_ref}  [{verdict}]")

    section(4, "Verify students: gated, signed, registered")
    students = distiller.list_students(TENANT)
    for st in students:
        ok = verify_artifact(st)
        print(f"    {st.ref:34s} signed+SBOM verified={ok}")

    section(5, "Brain serves the distilled student by profile (edge path)")
    served = {}
    for profile in ("edge-nano", "edge-small", "edge-balanced"):
        art = brain.active_model(TENANT, TEACHER, profile=profile)
        served[profile] = art
        print(f"    profile={profile:14s} -> {art.ref if art else None}")
    # unknown profile with no student falls back to the full teacher model
    fallback = brain.active_model(TENANT, TEACHER, profile="edge-tiny")
    print(f"    profile=edge-tiny (none)  -> {fallback.ref if fallback else None} (teacher fallback)")

    section(6, "Governance: audit chain")
    audit = get_audit_chain()
    distill_events = [e for e in audit.tail(1000, TENANT) if e.action.startswith("distill.")]
    print(f"    distill audit events: {len(distill_events)}  chain valid: {audit.verify()}")

    ok = (
        all(r.passed for r in reports)
        and len(students) >= 3
        and all(verify_artifact(st) for st in students)
        and all(served[p] is not None and served[p].name.endswith(f"-{p}") for p in served)
        and fallback is not None and fallback.name == TEACHER
        and len(distill_events) >= 3
        and audit.verify()
    )
    print("\nRESULT:", "PASS - distillation factory complete." if ok else "FAIL - an invariant did not hold.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
