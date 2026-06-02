from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from libs.schemas.common import utcnow


class JobStatus(str, Enum):
    queued = "queued"
    running = "running"
    succeeded = "succeeded"
    failed = "failed"


class GenerationRequest(BaseModel):
    tenant_id: str
    vertical: str = "weld-qc"
    seed_dataset_id: str = Field(description="The small real, labeled seed set")
    n_samples: int = Field(default=1000, ge=1, le=200_000)
    # 2b is fast/iterate; 14b is final quality. Mirrors Cosmos Predict tiers.
    quality: str = Field(default="2b", description="'2b' | '14b'")
    # Cosmos Transfer domain variations for sim-to-real.
    transfer_variations: list[str] = Field(
        default_factory=lambda: ["lighting", "weather", "wear"]
    )
    edge_case_prompts: list[str] = Field(default_factory=list)
    seed: int = 42


class GenerationJob(BaseModel):
    id: str
    request: GenerationRequest
    status: JobStatus = JobStatus.queued
    progress: float = 0.0
    output_dataset_id: str | None = None
    error: str | None = None
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
    # Audit/repro: how many produced vs auto-rejected by Reason critique.
    produced: int = 0
    rejected: int = 0
