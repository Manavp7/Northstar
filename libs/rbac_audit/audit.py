"""Append-only, hash-chained audit log. Each event hashes (prev_hash + payload)
so any tampering breaks the chain — verifiable end to end. Backed by a local
append-only file; an appliance would point this at WORM storage."""
from __future__ import annotations

import hashlib
import json
import os
import threading
from functools import lru_cache
from pathlib import Path

from libs.config import get_settings
from libs.schemas.audit import AuditEvent


def _digest(prev_hash: str, payload: dict) -> str:
    blob = prev_hash + json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()


class AuditChain:
    def __init__(self, path: str | None = None) -> None:
        self._lock = threading.Lock()
        self._events: list[AuditEvent] = []
        self._path = Path(path) if path else None
        if self._path:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._load()

    def _load(self) -> None:
        if self._path and self._path.exists():
            for line in self._path.read_text().splitlines():
                if line.strip():
                    self._events.append(AuditEvent.model_validate_json(line))

    def record(
        self,
        *,
        tenant_id: str,
        action: str,
        actor: str = "system",
        resource: str = "",
        detail: dict | None = None,
    ) -> AuditEvent:
        with self._lock:
            prev = self._events[-1].hash if self._events else ""
            seq = len(self._events) + 1
            payload = {
                "seq": seq,
                "tenant_id": tenant_id,
                "actor": actor,
                "action": action,
                "resource": resource,
                "detail": detail or {},
            }
            event = AuditEvent(
                **payload, prev_hash=prev, hash=_digest(prev, payload)
            )
            self._events.append(event)
            if self._path:
                with self._path.open("a") as fh:
                    fh.write(event.model_dump_json() + os.linesep)
            return event

    def verify(self) -> bool:
        """Recompute the chain; returns False if any link was tampered with."""
        prev = ""
        for e in self._events:
            payload = {
                "seq": e.seq,
                "tenant_id": e.tenant_id,
                "actor": e.actor,
                "action": e.action,
                "resource": e.resource,
                "detail": e.detail,
            }
            if e.prev_hash != prev or e.hash != _digest(prev, payload):
                return False
            prev = e.hash
        return True

    def tail(self, n: int = 50, tenant_id: str | None = None) -> list[AuditEvent]:
        events = self._events
        if tenant_id:
            events = [e for e in events if e.tenant_id == tenant_id]
        return events[-n:]


@lru_cache
def get_audit_chain() -> AuditChain:
    return AuditChain(get_settings().audit_log_path)
