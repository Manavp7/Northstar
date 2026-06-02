from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from libs.schemas.common import utcnow


class ModelStage(str, Enum):
    none = "none"
    staging = "staging"
    production = "production"
    archived = "archived"


class ModelCard(BaseModel):
    """Auto-generated governance artifact attached to every registered version
    (D3.1). Regulated buyers ask for these."""

    intended_use: str = "Industrial visual QC defect detection"
    training_data: str = ""
    eval_summary: str = ""
    readiness_passed: bool = False
    synthetic_to_real_ratio: str = ""
    limitations: str = "Validate on a held-out real set before each deployment."
    licenses: list[str] = Field(
        default_factory=lambda: ["Cosmos OpenMDW 1.1", "Nemotron Open Model License"]
    )
    generated_at: datetime = Field(default_factory=utcnow)


class ModelArtifact(BaseModel):
    name: str
    version: int = 1
    tenant_id: str
    vertical: str = "weld-qc"
    stage: ModelStage = ModelStage.none
    # NIM image reference the Brain pulls and serves at inference.
    nim_uri: str | None = None
    trained_on_dataset_id: str | None = None
    eval_report_id: str | None = None
    card: ModelCard = Field(default_factory=ModelCard)
    sbom_uri: str | None = None
    signature: str | None = None
    created_at: datetime = Field(default_factory=utcnow)

    @property
    def ref(self) -> str:
        return f"{self.name}:{self.version}"
