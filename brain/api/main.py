"""Engine #2 - Nemotron Brain API.

Endpoints: invoke the agent (returns the full audited trace), inspect runs,
list tools, manage the kill-switch, manage RAG knowledge, read the active
model, and drain the outbound feedback buffer (consumed by the seam).
"""
from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

from brain.service import BrainService, get_brain_service
from libs.apideps import metrics_endpoint, principal_from_headers
from libs.config import get_settings
from libs.rbac_audit import RBAC, Permission, Principal
from libs.rbac_audit.rbac import AuthorizationError
from libs.schemas.agent import AgentRequest, AgentResult
from libs.schemas.feedback import RuntimeMiss

app = FastAPI(
    title="ABC Nemotron Brain (Engine #2)",
    version="0.1.0",
    description="On-prem multimodal agent runtime: perceive, reason, act - audited, with a kill-switch.",
)


def service() -> BrainService:
    return get_brain_service()


@app.exception_handler(AuthorizationError)
async def _authz(_, exc: AuthorizationError):
    raise HTTPException(status_code=403, detail=str(exc))


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "engine": "brain", "mode": get_settings().mode.value}


@app.get("/metrics")
def metrics():
    return metrics_endpoint()


# ------------------------------------------------------------------ agent ----
@app.post("/agent/invoke", response_model=AgentResult)
def invoke(
    req: AgentRequest,
    svc: BrainService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> AgentResult:
    try:
        return svc.invoke(req, principal)
    except AuthorizationError as e:
        raise HTTPException(403, str(e)) from e


@app.get("/agent/runs", response_model=list[AgentResult])
def list_runs(
    tenant_id: str,
    svc: BrainService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> list[AgentResult]:
    RBAC.enforce(principal, Permission.audit_read)
    return svc.list_runs(tenant_id)


@app.get("/agent/runs/{run_id}", response_model=AgentResult)
def get_run(
    run_id: str,
    svc: BrainService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> AgentResult:
    RBAC.enforce(principal, Permission.audit_read)
    run = svc.get_run(run_id)
    if not run:
        raise HTTPException(404, "run not found")
    return run


# ------------------------------------------------------------------ tools ----
@app.get("/tools")
def list_tools(svc: BrainService = Depends(service)) -> list[dict]:
    from brain.tools import get_tool_registry

    return [
        {"name": t.name, "description": t.description, "actuating": t.actuating, "parameters": t.parameters}
        for t in get_tool_registry().list()
    ]


# -------------------------------------------------------------- killswitch ----
class KillSwitchRequest(BaseModel):
    tenant_id: str
    engage: bool


@app.get("/killswitch/{tenant_id}")
def killswitch_status(tenant_id: str, svc: BrainService = Depends(service)) -> dict:
    return {"tenant_id": tenant_id, "engaged": svc.killswitch.is_engaged(tenant_id)}


@app.post("/killswitch")
def set_killswitch(
    body: KillSwitchRequest,
    svc: BrainService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> dict:
    RBAC.enforce(principal, Permission.killswitch)
    if body.engage:
        svc.killswitch.engage(body.tenant_id)
    else:
        svc.killswitch.release(body.tenant_id)
    svc.audit.record(tenant_id=body.tenant_id, actor=principal.subject,
                     action="killswitch.engage" if body.engage else "killswitch.release")
    return {"tenant_id": body.tenant_id, "engaged": svc.killswitch.is_engaged(body.tenant_id)}


# ------------------------------------------------------------- knowledge ----
class KnowledgeItem(BaseModel):
    tenant_id: str
    text: str
    metadata: dict = {}


@app.post("/knowledge")
def add_knowledge(
    item: KnowledgeItem,
    svc: BrainService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> dict:
    RBAC.enforce(principal, Permission.dataset_write)
    kid = svc.memory.add(item.tenant_id, item.text, item.metadata)
    return {"id": kid}


@app.get("/knowledge")
def query_knowledge(
    tenant_id: str,
    q: str,
    k: int = 3,
    svc: BrainService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> dict:
    RBAC.enforce(principal, Permission.dataset_read)
    return {"results": svc.memory.query(tenant_id, q, k)}


# --------------------------------------------------------------- models ----
@app.get("/models/active")
def active_model(
    tenant_id: str,
    name: str = "weld-qc-detector",
    profile: str | None = None,
    svc: BrainService = Depends(service),
) -> dict:
    """Active model the Brain serves. Pass ``profile`` (e.g. edge-nano) to serve
    a distilled edge student when one exists, else the full model is served."""
    art = svc.active_model(tenant_id, name, profile)
    if not art:
        return {"active": None, "profile": profile}
    return {
        "active": art.ref,
        "stage": art.stage.value,
        "nim_uri": art.nim_uri,
        "profile": profile,
        "is_edge_student": profile is not None and art.name.endswith(f"-{profile}"),
    }


# -------------------------------------------------------------- feedback ----
@app.get("/feedback/pending", response_model=list[RuntimeMiss])
def pending_feedback(
    svc: BrainService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> list[RuntimeMiss]:
    RBAC.enforce(principal, Permission.audit_read)
    return svc.feedback.peek()
