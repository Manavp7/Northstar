"""Factory metadata store. In-memory, per-tenant scoped repositories for
datasets, samples, jobs, and eval reports. Swappable for Postgres later; the
interface is what the service depends on."""
from __future__ import annotations

import threading
from functools import lru_cache

from libs.schemas.dataset import Dataset, Sample
from libs.schemas.eval import EvalReport
from libs.schemas.generation import GenerationJob


class FactoryStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.datasets: dict[str, Dataset] = {}
        self.samples: dict[str, Sample] = {}
        self.jobs: dict[str, GenerationJob] = {}
        self.reports: dict[str, EvalReport] = {}

    # --- datasets ---
    def put_dataset(self, ds: Dataset) -> Dataset:
        with self._lock:
            self.datasets[ds.id] = ds
        return ds

    def get_dataset(self, tenant_id: str, dataset_id: str) -> Dataset:
        ds = self.datasets.get(dataset_id)
        if not ds or ds.tenant_id != tenant_id:  # isolation: tenant must match
            raise KeyError(dataset_id)
        return ds

    def list_datasets(self, tenant_id: str) -> list[Dataset]:
        return [d for d in self.datasets.values() if d.tenant_id == tenant_id]

    # --- samples ---
    def put_sample(self, sample: Sample) -> Sample:
        with self._lock:
            self.samples[sample.id] = sample
        return sample

    def get_samples(self, ids: list[str]) -> list[Sample]:
        return [self.samples[i] for i in ids if i in self.samples]

    # --- jobs ---
    def put_job(self, job: GenerationJob) -> GenerationJob:
        with self._lock:
            self.jobs[job.id] = job
        return job

    def get_job(self, job_id: str) -> GenerationJob:
        return self.jobs[job_id]

    def list_jobs(self, tenant_id: str) -> list[GenerationJob]:
        return [j for j in self.jobs.values() if j.request.tenant_id == tenant_id]

    # --- eval reports ---
    def put_report(self, report: EvalReport) -> EvalReport:
        with self._lock:
            self.reports[report.id] = report
        return report

    def get_report(self, report_id: str) -> EvalReport:
        return self.reports[report_id]


@lru_cache
def get_store() -> FactoryStore:
    return FactoryStore()
