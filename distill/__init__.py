"""Engine #3 - the Distillation Factory. Compresses a gated teacher model into a
smaller edge "student" (retention-gated), so the same model can run on-device /
low-power without giving up validated quality. Exposed through the Factory API."""
from distill.schemas import PROFILES, DistillReport, DistillRequest, SizeProfile
from distill.service import DistillService, get_distill_service

__all__ = [
    "PROFILES",
    "DistillReport",
    "DistillRequest",
    "SizeProfile",
    "DistillService",
    "get_distill_service",
]
