"""Telemetry consent (D3.5). Privacy-sensitive / on-prem buyers can refuse
outbound telemetry. Local metering (for invoicing) is unaffected; this only
governs what may leave the appliance.

Export is allowed only when BOTH hold:
  1. telemetry is globally enabled (``TELEMETRY_ENABLED``), and
  2. the tenant has consented (per-tenant override, else the configured default).
"""
from __future__ import annotations

import threading
from functools import lru_cache

from libs.config import get_settings


class ConsentRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._consent: dict[str, bool] = {}

    def set_consent(self, tenant_id: str, consented: bool) -> None:
        with self._lock:
            self._consent[tenant_id] = consented

    def has_consent(self, tenant_id: str) -> bool:
        with self._lock:
            if tenant_id in self._consent:
                return self._consent[tenant_id]
        return get_settings().telemetry_default_consent

    def export_allowed(self, tenant_id: str) -> bool:
        return get_settings().telemetry_enabled and self.has_consent(tenant_id)

    def status(self, tenant_id: str) -> dict:
        s = get_settings()
        return {
            "tenant_id": tenant_id,
            "telemetry_enabled": s.telemetry_enabled,
            "consented": self.has_consent(tenant_id),
            "export_allowed": self.export_allowed(tenant_id),
        }


@lru_cache
def get_consent_registry() -> ConsentRegistry:
    return ConsentRegistry()
