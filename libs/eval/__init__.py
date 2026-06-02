"""Eval harness: detection metrics, synthetic-realism metrics (FID/KID),
synthetic uplift, and the numeric readiness gate that decides whether a model
is allowed to ship (D1.3/D1.4)."""
from libs.eval.gate import evaluate_gate, load_thresholds
from libs.eval.metrics import (
    detection_metrics,
    fid,
    kid,
    synthetic_uplift,
)

__all__ = [
    "evaluate_gate",
    "load_thresholds",
    "detection_metrics",
    "fid",
    "kid",
    "synthetic_uplift",
]
