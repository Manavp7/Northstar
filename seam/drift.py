"""Drift detection. Watches the Brain's runtime confidence + miss volume and
decides when the deployed model has drifted enough to warrant a retrain. This
is what turns one-off feedback into an automatic improvement loop."""
from __future__ import annotations

import threading
from collections import deque
from functools import lru_cache

DRIFT_CONFIDENCE_FLOOR = 0.65  # rolling mean below this => drift
MISS_THRESHOLD = 2             # this many queued misses => retrain
WINDOW = 50


class DriftDetector:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._conf: dict[str, deque[float]] = {}
        self._misses: dict[str, int] = {}

    def observe(self, tenant_id: str, confidence: float, is_miss: bool) -> None:
        with self._lock:
            window = self._conf.setdefault(tenant_id, deque(maxlen=WINDOW))
            window.append(confidence)
            if is_miss:
                self._misses[tenant_id] = self._misses.get(tenant_id, 0) + 1

    def mean_confidence(self, tenant_id: str) -> float:
        window = self._conf.get(tenant_id)
        if not window:
            return 1.0
        return round(sum(window) / len(window), 4)

    def miss_count(self, tenant_id: str) -> int:
        return self._misses.get(tenant_id, 0)

    def should_retrain(self, tenant_id: str) -> tuple[bool, str]:
        misses = self.miss_count(tenant_id)
        mean = self.mean_confidence(tenant_id)
        if misses >= MISS_THRESHOLD:
            return True, f"{misses} runtime misses >= {MISS_THRESHOLD}"
        if mean < DRIFT_CONFIDENCE_FLOOR:
            return True, f"mean confidence {mean} < {DRIFT_CONFIDENCE_FLOOR}"
        return False, f"stable (misses={misses}, mean_conf={mean})"

    def reset(self, tenant_id: str) -> None:
        with self._lock:
            self._misses[tenant_id] = 0


@lru_cache
def get_drift_detector() -> DriftDetector:
    return DriftDetector()
