"""The seam - the closed loop that makes the two engines compound.

Factory -> registry (model published as a NIM) -> Brain serves it -> Brain
emits privacy-safe runtime misses -> seam publishes them to the Factory ->
drift detection triggers a targeted retrain. This is the defensible moat: the
system gets better the more it runs."""
from seam.drift import DriftDetector, get_drift_detector
from seam.publisher import SeamPublisher

__all__ = ["DriftDetector", "get_drift_detector", "SeamPublisher"]
