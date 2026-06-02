"""Prefect pipeline wrapper. When Prefect is installed the job runs as a proper
flow (observable, retryable, schedulable); otherwise it falls back to a plain
sequential call so dev needs no orchestrator. Same FactoryService underneath."""
from __future__ import annotations

from factory.service import FactoryService
from libs.schemas.generation import GenerationJob


def run_generation_flow(job_id: str) -> GenerationJob:
    svc = FactoryService()
    try:
        from prefect import flow, task  # type: ignore
    except Exception:
        return svc.run_job(job_id)

    @task(retries=2, retry_delay_seconds=5)
    def _run(jid: str) -> GenerationJob:
        return svc.run_job(jid)

    @flow(name="factory-generation")
    def _flow(jid: str) -> GenerationJob:
        return _run(jid)

    return _flow(job_id)
