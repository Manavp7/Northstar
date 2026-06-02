from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from libs.schemas.common import utcnow


class AuditEvent(BaseModel):
    """One link in the immutable, hash-chained audit log. Written on every
    perception, decision, and action (the Phase-7 spine)."""

    seq: int = 0
    tenant_id: str
    actor: str = "system"
    action: str
    resource: str = ""
    detail: dict[str, Any] = Field(default_factory=dict)
    prev_hash: str = ""
    hash: str = ""
    at: datetime = Field(default_factory=utcnow)
