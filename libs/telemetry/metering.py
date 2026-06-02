"""Usage metering for billing. Tracks the three sellable units from the GTM
plan: GPU-hours (Factory), agent-runs (Brain), and seats. Aggregates per tenant
so a usage/billing view can read it straight out."""
from __future__ import annotations

import threading
from collections import defaultdict
from functools import lru_cache

from pydantic import BaseModel


class UsageRecord(BaseModel):
    tenant_id: str
    gpu_hours: float = 0.0
    agent_runs: int = 0
    seats: int = 0
    generation_samples: int = 0


class Meter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._usage: dict[str, UsageRecord] = defaultdict(
            lambda: UsageRecord(tenant_id="")
        )

    def _rec(self, tenant_id: str) -> UsageRecord:
        rec = self._usage[tenant_id]
        if not rec.tenant_id:
            rec.tenant_id = tenant_id
        return rec

    def add_gpu_hours(self, tenant_id: str, hours: float) -> None:
        with self._lock:
            self._rec(tenant_id).gpu_hours += hours

    def add_agent_run(self, tenant_id: str, n: int = 1) -> None:
        with self._lock:
            self._rec(tenant_id).agent_runs += n

    def add_samples(self, tenant_id: str, n: int) -> None:
        with self._lock:
            self._rec(tenant_id).generation_samples += n

    def set_seats(self, tenant_id: str, seats: int) -> None:
        with self._lock:
            self._rec(tenant_id).seats = seats

    def usage(self, tenant_id: str) -> UsageRecord:
        with self._lock:
            return self._rec(tenant_id).model_copy()

    def all(self) -> list[UsageRecord]:
        with self._lock:
            return [r.model_copy() for r in self._usage.values()]


@lru_cache
def get_meter() -> Meter:
    return Meter()
