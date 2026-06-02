"""Global kill-switch. When engaged for a tenant, every actuating tool call is
blocked (perception/reasoning still run, so operators keep visibility). This is
the hard safety stop required for physical-world agents."""
from __future__ import annotations

import threading
from functools import lru_cache


class KillSwitch:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._engaged: set[str] = set()

    def engage(self, tenant_id: str) -> None:
        with self._lock:
            self._engaged.add(tenant_id)

    def release(self, tenant_id: str) -> None:
        with self._lock:
            self._engaged.discard(tenant_id)

    def is_engaged(self, tenant_id: str) -> bool:
        return tenant_id in self._engaged


@lru_cache
def get_killswitch() -> KillSwitch:
    return KillSwitch()
