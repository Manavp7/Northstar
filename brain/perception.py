"""Perception stage - Nemotron Nano Omni turns multimodal inputs (frames, audio,
text) into a structured Perception (detections + caption + embedding).

Adds a small content-addressed cache (D2.4): repeated/static scenes (same media
+ audio + objective) skip the model call, cutting GPU cost on lines that stare
at an unchanging fixture between parts. Disabled automatically when nothing
repeats; bounded so memory can't grow without limit."""
from __future__ import annotations

import hashlib
import threading
from collections import OrderedDict
from functools import lru_cache

from libs.modeladapters import get_nemotron_nano
from libs.modeladapters.nemotron import Perception
from libs.telemetry.metrics import PERCEPTION_CACHE

_CACHE_CAPACITY = 256


class PerceptionCache:
    """Bounded LRU keyed on the content of the perception request."""

    def __init__(self, capacity: int = _CACHE_CAPACITY) -> None:
        self._lock = threading.Lock()
        self._store: OrderedDict[str, Perception] = OrderedDict()
        self.capacity = capacity
        self.hits = 0
        self.misses = 0

    @staticmethod
    def key(media_uris: list[str], audio_uri: str | None, objective: str) -> str:
        blob = "|".join([*sorted(media_uris or []), audio_uri or "", objective or ""])
        return hashlib.sha256(blob.encode()).hexdigest()[:16]

    def get(self, k: str) -> Perception | None:
        with self._lock:
            if k in self._store:
                self._store.move_to_end(k)
                self.hits += 1
                return self._store[k].model_copy(deep=True)
            self.misses += 1
            return None

    def put(self, k: str, value: Perception) -> None:
        with self._lock:
            self._store[k] = value.model_copy(deep=True)
            self._store.move_to_end(k)
            while len(self._store) > self.capacity:
                self._store.popitem(last=False)

    def stats(self) -> dict:
        with self._lock:
            total = self.hits + self.misses
            return {
                "size": len(self._store),
                "capacity": self.capacity,
                "hits": self.hits,
                "misses": self.misses,
                "hit_rate": round(self.hits / total, 4) if total else 0.0,
            }

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


@lru_cache
def get_perception_cache() -> PerceptionCache:
    return PerceptionCache()


def perceive(
    media_uris: list[str],
    audio_uri: str | None,
    objective: str,
    *,
    use_cache: bool = True,
) -> Perception:
    cache = get_perception_cache()
    k = cache.key(media_uris, audio_uri, objective)
    if use_cache:
        cached = cache.get(k)
        if cached is not None:
            PERCEPTION_CACHE.labels(result="hit").inc()
            return cached
        PERCEPTION_CACHE.labels(result="miss").inc()
    result = get_nemotron_nano().perceive(media_uris, audio_uri, prompt=objective)
    if use_cache:
        cache.put(k, result)
    return result
