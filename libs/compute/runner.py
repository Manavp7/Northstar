"""Distributed compute runner. A thin task abstraction so heavy Factory work
(synthetic generation, distillation) can fan out across workers. Backend chosen
by ``COMPUTE_BACKEND``:

- **local** (default) : a bounded thread pool — deterministic, runs anywhere,
  zero infra. ``map`` preserves input order.
- **ray** : a Ray cluster (``ray`` imported lazily, connected to ``RAY_ADDRESS``)
  for real multi-node scale-out.

The interface is intentionally tiny (``map`` / ``submit``) so callers don't care
which backend is live.
"""
from __future__ import annotations

import threading
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from typing import Any, TypeVar

from libs.config import get_settings

T = TypeVar("T")
R = TypeVar("R")


class ComputeRunner:
    def __init__(self) -> None:
        s = get_settings()
        self.backend = (s.compute_backend or "local").lower()
        self.max_workers = max(1, s.compute_max_workers)
        self._lock = threading.Lock()
        self._ray = None
        if self.backend == "ray":
            self._ray = self._connect_ray()
            if self._ray is None:  # graceful fallback keeps dev working
                self.backend = "local"

    def _connect_ray(self):  # pragma: no cover - needs Ray
        try:
            import ray
        except ImportError:
            return None
        try:
            addr = get_settings().ray_address or None
            if not ray.is_initialized():
                ray.init(address=addr, ignore_reinit_error=True, logging_level="ERROR")
            return ray
        except Exception:
            return None

    def map(self, fn: Callable[[T], R], items: Iterable[T]) -> list[R]:
        items = list(items)
        if not items:
            return []
        if self.backend == "ray" and self._ray is not None:  # pragma: no cover
            remote = self._ray.remote(fn)
            return self._ray.get([remote.remote(x) for x in items])
        if self.max_workers == 1 or len(items) == 1:
            return [fn(x) for x in items]
        with ThreadPoolExecutor(max_workers=min(self.max_workers, len(items))) as ex:
            return list(ex.map(fn, items))

    def submit(self, fn: Callable[..., R], *args: Any, **kwargs: Any) -> R:
        if self.backend == "ray" and self._ray is not None:  # pragma: no cover
            return self._ray.get(self._ray.remote(fn).remote(*args, **kwargs))
        return fn(*args, **kwargs)

    def info(self) -> dict:
        return {"backend": self.backend, "max_workers": self.max_workers}


@lru_cache
def get_compute_runner() -> ComputeRunner:
    return ComputeRunner()
