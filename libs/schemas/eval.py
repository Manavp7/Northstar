from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from libs.schemas.common import utcnow


class EvalThresholds(BaseModel):
    """Numeric definition of 'production-ready' per vertical (D1.3). The eval
    gate refuses to register a model that misses any of these."""

    min_recall: float = 0.995
    max_false_reject_rate: float = 0.02
    min_synthetic_uplift: float = 0.0  # accuracy gain vs real-only baseline
    max_fid: float = 50.0  # synthetic realism ceiling (lower is better)


class ReadinessGate(BaseModel):
    passed: bool
    reasons: list[str] = Field(default_factory=list)


class EvalReport(BaseModel):
    """Measured on a held-out REAL set, before/after synthetic augmentation."""

    id: str
    tenant_id: str
    model_ref: str
    dataset_id: str
    # Core detection metrics on held-out real data.
    recall: float
    precision: float
    false_reject_rate: float
    # Synthetic realism + value-add metrics (D1.4).
    fid: float = 0.0
    kid: float = 0.0
    real_only_accuracy: float = 0.0
    augmented_accuracy: float = 0.0
    thresholds: EvalThresholds = Field(default_factory=EvalThresholds)
    gate: ReadinessGate | None = None
    created_at: datetime = Field(default_factory=utcnow)

    @property
    def synthetic_uplift(self) -> float:
        return round(self.augmented_accuracy - self.real_only_accuracy, 4)
