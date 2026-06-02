"""BrainService - owns agent run storage, active-model resolution from the
registry (the seam: Brain serves what the Factory shipped), RAG memory, the
kill-switch, and the outbound feedback buffer."""
from __future__ import annotations

import threading
from functools import lru_cache

from brain.feedback import get_feedback_buffer
from brain.killswitch import get_killswitch
from brain.memory import get_memory
from brain.orchestration import run_agent
from libs.rbac_audit import Principal, get_audit_chain
from libs.registry import get_registry
from libs.schemas.agent import AgentRequest, AgentResult
from libs.schemas.model import ModelArtifact


class BrainService:
    def __init__(self) -> None:
        self.registry = get_registry()
        self.memory = get_memory()
        self.killswitch = get_killswitch()
        self.feedback = get_feedback_buffer()
        self.audit = get_audit_chain()

    def active_model(
        self, tenant_id: str, name: str = "weld-qc-detector", profile: str | None = None
    ) -> ModelArtifact | None:
        """Resolve the model the Brain should serve. With ``profile`` set (e.g.
        ``edge-nano``) it prefers the distilled student ``{name}-{profile}`` so
        Engine #3 output runs on the edge; it falls back to the full teacher
        model when no student exists for that profile yet."""
        target = f"{name}-{profile}" if profile else name
        art = self._resolve(tenant_id, target)
        if art is None and profile:
            art = self._resolve(tenant_id, name)
        return art

    def _resolve(self, tenant_id: str, name: str) -> ModelArtifact | None:
        prod = self.registry.production(name)
        if prod and prod.tenant_id == tenant_id:
            return prod
        try:
            art = self.registry.get(name)
            return art if art.tenant_id == tenant_id else None
        except KeyError:
            return None

    def invoke(self, req: AgentRequest, principal: Principal) -> AgentResult:
        active = self.active_model(req.tenant_id)
        result = run_agent(req, principal, active_model=active.ref if active else None)
        _RUNS.put(result)
        return result

    def get_run(self, run_id: str) -> AgentResult | None:
        return _RUNS.get(run_id)

    def list_runs(self, tenant_id: str) -> list[AgentResult]:
        return _RUNS.list(tenant_id)


class _RunStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._runs: dict[str, AgentResult] = {}

    def put(self, r: AgentResult) -> None:
        with self._lock:
            self._runs[r.run_id] = r

    def get(self, run_id: str) -> AgentResult | None:
        return self._runs.get(run_id)

    def list(self, tenant_id: str) -> list[AgentResult]:
        return [r for r in self._runs.values() if r.tenant_id == tenant_id]


_RUNS = _RunStore()


@lru_cache
def get_brain_service() -> BrainService:
    return BrainService()
