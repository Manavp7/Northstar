"""FactoryService - orchestrates the whole Engine #1 loop and owns the side
effects: metering, audit, registry. The API and the Prefect pipeline both call
into this so behavior is identical however it's triggered."""
from __future__ import annotations

import uuid

from factory.curation import ingest_seed
from factory.evaluate import evaluate_model
from factory.generation import generate_samples
from factory.posttrain import post_train
from factory.reason import label_and_filter
from factory.store import get_store
from libs.rbac_audit import get_audit_chain
from libs.registry import build_model_card, get_registry
from libs.schemas.dataset import Dataset, DatasetKind, DatasetStats
from libs.schemas.eval import EvalReport
from libs.schemas.generation import GenerationJob, GenerationRequest, JobStatus
from libs.schemas.model import ModelArtifact, ModelStage
from libs.telemetry import GENERATION_JOBS, get_logger, get_meter

log = get_logger("factory")


class FactoryService:
    def __init__(self) -> None:
        self.store = get_store()
        self.registry = get_registry()
        self.meter = get_meter()
        self.audit = get_audit_chain()

    # ---- datasets ----
    def create_seed_dataset(
        self, tenant_id: str, name: str, raw_samples: list[dict], vertical: str = "weld-qc"
    ) -> Dataset:
        dataset, samples = ingest_seed(tenant_id, name, raw_samples, vertical)
        for s in samples:
            self.store.put_sample(s)
        self.store.put_dataset(dataset)
        self.audit.record(
            tenant_id=tenant_id,
            action="dataset.create_seed",
            resource=dataset.id,
            detail={"n_real": dataset.stats.n_real, "vertical": vertical},
        )
        return dataset

    # ---- generation job (the pipeline) ----
    def submit_job(self, req: GenerationRequest) -> GenerationJob:
        job = GenerationJob(id=uuid.uuid4().hex[:12], request=req)
        self.store.put_job(job)
        GENERATION_JOBS.labels(tenant=req.tenant_id, status="queued").inc()
        self.audit.record(
            tenant_id=req.tenant_id, action="job.submit", resource=job.id,
            detail={"n_samples": req.n_samples, "quality": req.quality},
        )
        return job

    def run_job(self, job_id: str) -> GenerationJob:
        job = self.store.get_job(job_id)
        req = job.request
        try:
            job.status = JobStatus.running
            self._touch(job, 0.05)

            seed_ds = self.store.get_dataset(req.tenant_id, req.seed_dataset_id)

            # generate -> reason/label -> filter
            raw = generate_samples(req)
            self._touch(job, 0.5)
            kept, rejected = label_and_filter(raw)
            for s in kept:
                self.store.put_sample(s)
            self._touch(job, 0.7)

            # build augmented (mixed) dataset = real seed + kept synthetic
            augmented = self._build_augmented(seed_ds, kept, rejected)
            self.store.put_dataset(augmented)

            # post-train -> evaluate -> gate -> register
            artifact = post_train(augmented)
            report = evaluate_model(augmented, model_ref=artifact.ref)
            self.store.put_report(report)
            artifact.eval_report_id = report.id
            artifact.card = build_model_card(augmented, report)
            self._touch(job, 0.9)

            gate_ok = bool(report.gate and report.gate.passed)
            if gate_ok:
                # Supply-chain: sign + attach an SBOM before the model can ship.
                from security.supplychain import sign_artifact

                sign_artifact(artifact)
                self.registry.register(artifact, gate_passed=True)
                self.audit.record(
                    tenant_id=req.tenant_id, action="model.register",
                    resource=artifact.ref,
                    detail={"eval": report.id, "gate": "pass", "signed": bool(artifact.signature)},
                )
            else:
                self.audit.record(
                    tenant_id=req.tenant_id, action="model.gate_blocked",
                    resource=artifact.ref,
                    detail={"reasons": report.gate.reasons if report.gate else []},
                )

            # metering: GPU-hours proxy + samples produced
            self.meter.add_samples(req.tenant_id, augmented.stats.n_synthetic)
            self.meter.add_gpu_hours(req.tenant_id, round(augmented.stats.n_synthetic / 500.0, 3))

            job.output_dataset_id = augmented.id
            job.produced = augmented.stats.n_synthetic
            job.rejected = rejected
            job.status = JobStatus.succeeded
            self._touch(job, 1.0)
            GENERATION_JOBS.labels(tenant=req.tenant_id, status="succeeded").inc()
        except Exception as e:  # noqa: BLE001
            job.status = JobStatus.failed
            job.error = str(e)
            self._touch(job, job.progress)
            GENERATION_JOBS.labels(tenant=req.tenant_id, status="failed").inc()
            log.error("job_failed", job_id=job_id, error=str(e))
        return job

    def _build_augmented(self, seed: Dataset, kept_samples, rejected: int) -> Dataset:
        class_counts = dict(seed.stats.class_counts)
        for s in kept_samples:
            for c in (s.label.classes if s.label else []):
                class_counts[c] = class_counts.get(c, 0) + 1
        return Dataset(
            id=uuid.uuid4().hex[:12],
            tenant_id=seed.tenant_id,
            name=f"{seed.name}-augmented",
            kind=DatasetKind.mixed,
            version=seed.version + 1,
            vertical=seed.vertical,
            parent_dataset_id=seed.id,
            sample_ids=seed.sample_ids + [s.id for s in kept_samples],
            stats=DatasetStats(
                n_real=seed.stats.n_real,
                n_synthetic=len(kept_samples),
                class_counts=class_counts,
                rejected=rejected,
            ),
        )

    def _touch(self, job: GenerationJob, progress: float) -> None:
        from libs.schemas.common import utcnow

        job.progress = round(progress, 3)
        job.updated_at = utcnow()
        self.store.put_job(job)

    # ---- models ----
    def promote(self, name: str, version: int, stage: ModelStage, tenant_id: str) -> ModelArtifact:
        art = self.registry.promote(name, version, stage)
        self.audit.record(
            tenant_id=tenant_id, action="model.promote", resource=art.ref,
            detail={"stage": stage.value},
        )
        return art

    def get_report(self, report_id: str) -> EvalReport:
        return self.store.get_report(report_id)
