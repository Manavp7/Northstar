from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from libs.schemas.common import utcnow


class RuntimeMiss(BaseModel):
    """Privacy-safe feedback from the Brain back to the Factory (D1.1).

    Carries ONLY a failure prompt + metadata + an optional embedding — never
    raw client imagery. The Factory turns these into new generation prompts.
    """

    tenant_id: str
    vertical: str = "weld-qc"
    failure_prompt: str = Field(
        description="Natural-language description of the missed scenario"
    )
    metadata: dict[str, Any] = Field(default_factory=dict)
    embedding: list[float] | None = Field(
        default=None, description="Optional feature vector; no raw pixels"
    )
    model_ref: str | None = None
    confidence: float = 0.0
    at: datetime = Field(default_factory=utcnow)

    def is_privacy_safe(self) -> bool:
        """Guard: reject anything that looks like a raw asset reference."""
        banned = ("s3://", "file://", "http://", "https://", "/tenants/")
        blob = (self.failure_prompt + str(self.metadata)).lower()
        return not any(b in blob for b in banned)
