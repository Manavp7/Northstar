from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel, Field


def utcnow() -> datetime:
    return datetime.now(UTC)


class TenantRef(BaseModel):
    """Per-client isolation key. Every dataset, model, and agent run is scoped
    to a tenant; storage namespaces and audit records carry it."""

    tenant_id: str = Field(description="Stable client identifier, e.g. 'acme-weld'")


class Provenance(BaseModel):
    """Attached to every synthetic sample so generation is auditable and
    reproducible (generator + seed), per the data-strategy moat."""

    generator: str = Field(description="e.g. 'cosmos-predict-2.5-2b'")
    seed: int
    source: str = Field(default="synthetic", description="'real' | 'synthetic'")
    parent_sample_id: str | None = None
    created_at: datetime = Field(default_factory=utcnow)
