"""Schemas for Engine #3 - the Distillation Factory. Compresses a validated
teacher model into a smaller edge "student" for on-device / low-power inference,
while a gate guarantees the student retains enough of the teacher's quality."""
from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from libs.schemas.common import utcnow


class SizeProfile(str, Enum):
    edge_nano = "edge-nano"        # smallest / fastest; for MCUs + Jetson Nano
    edge_small = "edge-small"      # small footprint, strong retention
    edge_balanced = "edge-balanced"  # near-teacher accuracy, modest speedup


class ProfileSpec(BaseModel):
    size_ratio: float          # student params / teacher params
    target_speedup: float      # inference latency improvement (x)
    base_retention: float      # expected quality retention vs teacher
    min_retention: float       # gate floor


PROFILES: dict[SizeProfile, ProfileSpec] = {
    SizeProfile.edge_nano: ProfileSpec(size_ratio=0.12, target_speedup=4.5, base_retention=0.965, min_retention=0.95),
    SizeProfile.edge_small: ProfileSpec(size_ratio=0.25, target_speedup=3.0, base_retention=0.98, min_retention=0.96),
    SizeProfile.edge_balanced: ProfileSpec(size_ratio=0.5, target_speedup=1.8, base_retention=0.99, min_retention=0.97),
}


class DistillRequest(BaseModel):
    tenant_id: str
    teacher_ref: str                       # "name" or "name:version"
    profile: SizeProfile = SizeProfile.edge_small
    calibration_dataset_id: str | None = None
    teacher_params_m: float = 350.0        # teacher size (millions of params)


class DistillReport(BaseModel):
    id: str
    tenant_id: str
    teacher_ref: str
    student_ref: str
    profile: SizeProfile
    teacher_recall: float
    student_recall: float
    retention: float                       # student_recall / teacher_recall
    min_retention: float
    latency_speedup: float
    size_ratio: float
    teacher_params_m: float
    student_params_m: float
    passed: bool
    reasons: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utcnow)
