from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from libs.schemas.common import Provenance, utcnow


class DatasetKind(str, Enum):
    real = "real"
    synthetic = "synthetic"
    mixed = "mixed"


class SampleLabel(BaseModel):
    """A label produced by humans (seed set) or Cosmos Reason (auto-label)."""

    classes: list[str] = Field(default_factory=list)
    # Normalized bounding boxes [x, y, w, h] in 0..1, optional per class.
    boxes: list[list[float]] = Field(default_factory=list)
    confidence: float = 1.0
    annotator: str = "human"  # 'human' | 'cosmos-reason'


class Sample(BaseModel):
    id: str
    uri: str = Field(description="Object-store URI of the image/clip/sensor blob")
    label: SampleLabel | None = None
    provenance: Provenance | None = None
    # Reason critique score in 0..1; low scores are auto-rejected.
    plausibility: float = 1.0


class DatasetStats(BaseModel):
    n_real: int = 0
    n_synthetic: int = 0
    class_counts: dict[str, int] = Field(default_factory=dict)
    rejected: int = 0

    @property
    def total(self) -> int:
        return self.n_real + self.n_synthetic


class Dataset(BaseModel):
    id: str
    tenant_id: str
    name: str
    kind: DatasetKind
    version: int = 1
    vertical: str = "weld-qc"
    parent_dataset_id: str | None = None
    sample_ids: list[str] = Field(default_factory=list)
    stats: DatasetStats = Field(default_factory=DatasetStats)
    created_at: datetime = Field(default_factory=utcnow)
