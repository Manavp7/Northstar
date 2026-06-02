"""Reason / auto-label / auto-reject. Cosmos Reason critiques each synthetic
sample, assigns a plausibility score + label, and drops samples below the
plausibility floor so only realistic data reaches training."""
from __future__ import annotations

from libs.modeladapters import get_cosmos_reason
from libs.modeladapters.cosmos import GeneratedSample
from libs.schemas.dataset import Sample

PLAUSIBILITY_FLOOR = 0.7


def label_and_filter(samples: list[Sample]) -> tuple[list[Sample], int]:
    """Returns (kept_samples, n_rejected)."""
    reason = get_cosmos_reason()
    kept: list[Sample] = []
    rejected = 0
    for s in samples:
        # Reconstruct a minimal GeneratedSample view for the critique call.
        gen = GeneratedSample(
            uri=s.uri,
            seed=s.provenance.seed if s.provenance else 0,
            prompt="",
            defect=bool(s.label and "defect" in s.label.classes),
        )
        critique = reason.critique(gen)
        if critique.plausibility < PLAUSIBILITY_FLOOR:
            rejected += 1
            continue
        if s.label:
            s.label.classes = critique.classes
            s.label.confidence = critique.plausibility
            s.label.annotator = "cosmos-reason"
        s.plausibility = critique.plausibility
        kept.append(s)
    return kept, rejected
