"""Outbound feedback buffer (the seam's Brain side). Low-confidence / missed
scenarios are turned into privacy-safe RuntimeMiss records and queued here; the
seam publisher drains them to the Factory. Only prompts + metadata + embeddings
leave - never raw client imagery."""
from __future__ import annotations

import threading
from functools import lru_cache

from libs.schemas.feedback import RuntimeMiss


class FeedbackBuffer:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._items: list[RuntimeMiss] = []

    def add(self, miss: RuntimeMiss) -> None:
        # Hard guard: refuse to buffer anything that isn't privacy-safe.
        if not miss.is_privacy_safe():
            raise ValueError("refusing to buffer non-privacy-safe feedback")
        with self._lock:
            self._items.append(miss)

    def drain(self) -> list[RuntimeMiss]:
        with self._lock:
            items, self._items = self._items, []
        return items

    def peek(self) -> list[RuntimeMiss]:
        with self._lock:
            return list(self._items)


@lru_cache
def get_feedback_buffer() -> FeedbackBuffer:
    return FeedbackBuffer()
