"""Seam publisher. Drains the Brain's privacy-safe feedback buffer into the
Factory and, when drift is detected, submits a targeted retrain job whose
generation prompts are exactly the scenarios the Brain has been missing.

In-process here (both engines share the registry/audit singletons). Across
appliances the same logic runs over HTTP via the SDK - identical contract."""
from __future__ import annotations

from brain.service import BrainService, get_brain_service
from factory.service import FactoryService
from libs.schemas.generation import GenerationJob, GenerationRequest
from libs.telemetry import get_logger
from seam.drift import get_drift_detector

log = get_logger("seam")


class SeamPublisher:
    def __init__(self, factory: FactoryService | None = None, brain: BrainService | None = None) -> None:
        self.factory = factory or FactoryService()
        self.brain = brain or get_brain_service()
        self.drift = get_drift_detector()

    def collect(self) -> list:
        """Drain the Brain feedback buffer; feed drift detector; keep only
        privacy-safe misses. Returns the misses for transparency."""
        misses = self.brain.feedback.drain()
        safe = []
        for m in misses:
            if not m.is_privacy_safe():
                self.factory.audit.record(
                    tenant_id=m.tenant_id, action="seam.feedback_rejected",
                    detail={"reason": "not privacy-safe"},
                )
                continue
            self.drift.observe(m.tenant_id, m.confidence, is_miss=True)
            self.factory.audit.record(
                tenant_id=m.tenant_id, action="seam.feedback_ingested",
                detail={"prompt": m.failure_prompt, "model": m.model_ref},
            )
            safe.append(m)
        return safe

    def maybe_retrain(self, tenant_id: str, misses: list) -> GenerationJob | None:
        """If drift fires, submit a generation job whose edge-case prompts are
        the missed scenarios, then run it (publishing a new model version)."""
        should, reason = self.drift.should_retrain(tenant_id)
        if not should:
            log.info("no_retrain", tenant=tenant_id, reason=reason)
            return None

        datasets = self.factory.store.list_datasets(tenant_id)
        if not datasets:
            log.error("retrain_no_seed", tenant=tenant_id)
            return None
        seed = max(datasets, key=lambda d: d.stats.n_real)
        prompts = [m.failure_prompt for m in misses] or ["edge-case retrain"]

        req = GenerationRequest(
            tenant_id=tenant_id,
            vertical=seed.vertical,
            seed_dataset_id=seed.id,
            n_samples=400,
            edge_case_prompts=prompts,
        )
        self.factory.audit.record(
            tenant_id=tenant_id, action="seam.retrain_triggered",
            detail={"reason": reason, "edge_cases": len(prompts)},
        )
        job = self.factory.submit_job(req)
        job = self.factory.run_job(job.id)
        self.drift.reset(tenant_id)
        return job

    def run_once(self, tenant_id: str) -> dict:
        """One full seam cycle: collect feedback -> maybe retrain."""
        misses = self.collect()
        job = self.maybe_retrain(tenant_id, misses)
        active = self.brain.active_model(tenant_id)
        return {
            "ingested_misses": len(misses),
            "retrained": bool(job),
            "new_job": job.id if job else None,
            "new_model": active.ref if active else None,
        }
