"""Engine #1 - Cosmos Factory API.

Endpoints cover the full loop: seed datasets -> generation jobs -> eval reports
-> model registry -> privacy-safe runtime feedback (the seam input) -> usage.
RBAC is enforced per route; every mutation is written to the audit chain.
"""
from __future__ import annotations

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from distill import PROFILES, DistillReport, DistillRequest, get_distill_service
from factory.pipeline import run_generation_flow
from factory.service import FactoryService
from ingest import ConnectorKind, get_connector_registry
from ingest.base import ConnectorError, FrameConnector, SignalConnector
from libs.apideps import metrics_endpoint, principal_from_headers
from libs.config import get_settings
from libs.rbac_audit import RBAC, Permission, Principal
from libs.rbac_audit.rbac import AuthorizationError
from libs.schemas.dataset import Dataset
from libs.schemas.eval import EvalReport
from libs.schemas.feedback import RuntimeMiss
from libs.schemas.generation import GenerationJob, GenerationRequest
from libs.schemas.model import ModelArtifact, ModelStage
from libs.telemetry import get_consent_registry

app = FastAPI(
    title="ABC Cosmos Factory (Engine #1)",
    version="0.1.0",
    description="Synthetic data generation, auto-labeling, eval-as-gate, and model registry.",
)


def service() -> FactoryService:
    return FactoryService()


@app.exception_handler(AuthorizationError)
async def _authz(_, exc: AuthorizationError):
    raise HTTPException(status_code=403, detail=str(exc))


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "engine": "factory", "mode": get_settings().mode.value}


@app.get("/metrics")
def metrics():
    return metrics_endpoint()


# ---------------------------------------------------------------- datasets ----
class SeedDatasetRequest(BaseModel):
    tenant_id: str
    name: str
    vertical: str = "weld-qc"
    samples: list[dict] = Field(
        default_factory=list,
        description='[{"uri"|"bytes", "classes":[...], "defect":bool}]',
    )


@app.post("/datasets", response_model=Dataset)
def create_seed_dataset(
    body: SeedDatasetRequest,
    svc: FactoryService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> Dataset:
    RBAC.enforce(principal, Permission.dataset_write)
    return svc.create_seed_dataset(body.tenant_id, body.name, body.samples, body.vertical)


@app.get("/datasets", response_model=list[Dataset])
def list_datasets(
    tenant_id: str,
    svc: FactoryService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> list[Dataset]:
    RBAC.enforce(principal, Permission.dataset_read)
    return svc.store.list_datasets(tenant_id)


@app.get("/datasets/{dataset_id}", response_model=Dataset)
def get_dataset(
    dataset_id: str,
    tenant_id: str,
    svc: FactoryService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> Dataset:
    RBAC.enforce(principal, Permission.dataset_read)
    try:
        return svc.store.get_dataset(tenant_id, dataset_id)
    except KeyError:
        raise HTTPException(404, "dataset not found") from None


# -------------------------------------------------------------------- jobs ----
@app.post("/jobs", response_model=GenerationJob)
def submit_job(
    req: GenerationRequest,
    background: BackgroundTasks,
    svc: FactoryService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> GenerationJob:
    RBAC.enforce(principal, Permission.generation_run)
    # validate seed dataset exists + is owned by tenant
    try:
        svc.store.get_dataset(req.tenant_id, req.seed_dataset_id)
    except KeyError:
        raise HTTPException(400, "seed_dataset_id not found for tenant") from None
    job = svc.submit_job(req)
    background.add_task(run_generation_flow, job.id)
    return job


@app.get("/jobs", response_model=list[GenerationJob])
def list_jobs(
    tenant_id: str,
    svc: FactoryService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> list[GenerationJob]:
    RBAC.enforce(principal, Permission.dataset_read)
    return svc.store.list_jobs(tenant_id)


@app.get("/jobs/{job_id}", response_model=GenerationJob)
def get_job(
    job_id: str,
    svc: FactoryService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> GenerationJob:
    RBAC.enforce(principal, Permission.dataset_read)
    try:
        return svc.store.get_job(job_id)
    except KeyError:
        raise HTTPException(404, "job not found") from None


# -------------------------------------------------------------------- eval ----
@app.get("/eval/{report_id}", response_model=EvalReport)
def get_eval(
    report_id: str,
    svc: FactoryService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> EvalReport:
    RBAC.enforce(principal, Permission.dataset_read)
    try:
        return svc.get_report(report_id)
    except KeyError:
        raise HTTPException(404, "report not found") from None


# ------------------------------------------------------------------ models ----
@app.get("/models", response_model=list[ModelArtifact])
def list_models(
    tenant_id: str,
    svc: FactoryService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> list[ModelArtifact]:
    RBAC.enforce(principal, Permission.dataset_read)
    return svc.registry.list(tenant_id)


class PromoteRequest(BaseModel):
    tenant_id: str
    version: int
    stage: ModelStage = ModelStage.production


@app.post("/models/{name}/promote", response_model=ModelArtifact)
def promote_model(
    name: str,
    body: PromoteRequest,
    svc: FactoryService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> ModelArtifact:
    RBAC.enforce(principal, Permission.model_promote)
    try:
        return svc.promote(name, body.version, body.stage, body.tenant_id)
    except KeyError:
        raise HTTPException(404, "model not found") from None


# --------------------------------------------------------------- feedback ----
class FeedbackResponse(BaseModel):
    accepted: bool
    reason: str = ""
    suggested_request: GenerationRequest | None = None


@app.post("/feedback", response_model=FeedbackResponse)
def runtime_feedback(
    miss: RuntimeMiss,
    svc: FactoryService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> FeedbackResponse:
    """The seam input: the Brain reports a privacy-safe runtime miss; the
    Factory turns it into a targeted generation request (edge-case prompt)."""
    RBAC.enforce(principal, Permission.generation_run)
    if not miss.is_privacy_safe():
        svc.audit.record(
            tenant_id=miss.tenant_id, action="feedback.rejected",
            detail={"reason": "not privacy-safe"},
        )
        return FeedbackResponse(accepted=False, reason="payload not privacy-safe")
    svc.audit.record(
        tenant_id=miss.tenant_id, action="feedback.accepted",
        detail={"prompt": miss.failure_prompt, "model": miss.model_ref},
    )
    datasets = svc.store.list_datasets(miss.tenant_id)
    seed_id = datasets[0].id if datasets else ""
    suggested = GenerationRequest(
        tenant_id=miss.tenant_id,
        vertical=miss.vertical,
        seed_dataset_id=seed_id,
        n_samples=500,
        edge_case_prompts=[miss.failure_prompt],
    )
    return FeedbackResponse(accepted=True, suggested_request=suggested)


# ----------------------------------------------------------------- usage ----
@app.get("/usage/{tenant_id}")
def usage(
    tenant_id: str,
    svc: FactoryService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> dict:
    RBAC.enforce(principal, Permission.dataset_read)
    return svc.meter.usage(tenant_id).model_dump()


# ----------------------------------------------------- telemetry consent ----
class ConsentRequest(BaseModel):
    tenant_id: str
    consented: bool


@app.get("/telemetry/consent/{tenant_id}")
def get_consent(
    tenant_id: str,
    principal: Principal = Depends(principal_from_headers),
) -> dict:
    RBAC.enforce(principal, Permission.dataset_read)
    return get_consent_registry().status(tenant_id)


@app.post("/telemetry/consent")
def set_consent(
    body: ConsentRequest,
    svc: FactoryService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> dict:
    RBAC.enforce(principal, Permission.model_promote)
    reg = get_consent_registry()
    reg.set_consent(body.tenant_id, body.consented)
    svc.audit.record(
        tenant_id=body.tenant_id,
        action="telemetry.consent",
        detail={"consented": body.consented},
    )
    return reg.status(body.tenant_id)


# -------------------------------------------------- distillation (Engine 3) ----
@app.get("/distill/profiles")
def distill_profiles() -> dict:
    return {k.value: v.model_dump() for k, v in PROFILES.items()}


@app.post("/distill", response_model=DistillReport)
def run_distillation(
    body: DistillRequest,
    principal: Principal = Depends(principal_from_headers),
) -> DistillReport:
    """Compress a gated teacher model into an edge student (retention-gated)."""
    RBAC.enforce(principal, Permission.model_register)
    try:
        return get_distill_service().distill(body)
    except KeyError:
        raise HTTPException(404, "teacher model not found") from None


@app.get("/distill", response_model=list[DistillReport])
def list_distillations(
    tenant_id: str,
    principal: Principal = Depends(principal_from_headers),
) -> list[DistillReport]:
    RBAC.enforce(principal, Permission.dataset_read)
    return get_distill_service().list_reports(tenant_id)


@app.get("/students", response_model=list[ModelArtifact])
def list_students(
    tenant_id: str,
    principal: Principal = Depends(principal_from_headers),
) -> list[ModelArtifact]:
    RBAC.enforce(principal, Permission.dataset_read)
    return get_distill_service().list_students(tenant_id)


# --------------------------------------------------------------- auth (dev) ----
class DevTokenRequest(BaseModel):
    subject: str = "demo-user"
    tenant_id: str = "acme-weld"
    roles: list[str] = Field(default_factory=lambda: ["admin"])
    ttl_seconds: int = 3600


@app.post("/auth/dev-token")
def mint_dev_token(body: DevTokenRequest) -> dict:
    """Mint a local HS256 dev token for demos / the console's real mode. Refused
    when a real OIDC issuer is configured (use the IdP instead)."""
    s = get_settings()
    if s.oidc_issuer or s.oidc_jwks_url:
        raise HTTPException(400, "real OIDC configured; obtain tokens from the issuer")
    from libs.auth import issue_dev_token

    token = issue_dev_token(body.subject, body.tenant_id, body.roles, body.ttl_seconds)
    return {"access_token": token, "token_type": "bearer", "expires_in": body.ttl_seconds}


# ------------------------------------------------------------ connectors ----
class RegisterConnectorRequest(BaseModel):
    tenant_id: str
    connector_id: str
    kind: ConnectorKind
    uri: str
    vertical: str = "weld-qc"


class ConnectorIngestRequest(BaseModel):
    tenant_id: str
    name: str
    n_frames: int = 200
    vertical: str = "weld-qc"


@app.get("/connectors")
def list_connectors(
    tenant_id: str,
    principal: Principal = Depends(principal_from_headers),
) -> list[dict]:
    RBAC.enforce(principal, Permission.dataset_read)
    return [c.descriptor() for c in get_connector_registry().list(tenant_id)]


@app.post("/connectors")
def register_connector(
    body: RegisterConnectorRequest,
    principal: Principal = Depends(principal_from_headers),
) -> dict:
    RBAC.enforce(principal, Permission.dataset_write)
    conn = get_connector_registry().register(
        body.tenant_id, body.connector_id, body.kind, body.uri, vertical=body.vertical
    )
    return conn.descriptor()


@app.post("/connectors/{connector_id}/ingest", response_model=Dataset)
def ingest_from_connector(
    connector_id: str,
    body: ConnectorIngestRequest,
    svc: FactoryService = Depends(service),
    principal: Principal = Depends(principal_from_headers),
) -> Dataset:
    """Pull N frames off a frame connector and curate them into a seed dataset —
    the code behind golden-path step 1 (camera -> tenant namespace)."""
    RBAC.enforce(principal, Permission.dataset_write)
    try:
        conn = get_connector_registry().get(body.tenant_id, connector_id)
    except ConnectorError:
        raise HTTPException(404, "connector not found") from None
    if not isinstance(conn, FrameConnector):
        raise HTTPException(400, "connector does not produce image frames") from None
    frames = [f.model_dump() for f in conn.pull(body.n_frames)]
    return svc.create_seed_dataset(body.tenant_id, body.name, frames, body.vertical)


@app.get("/connectors/{connector_id}/signals")
def read_connector_signals(
    connector_id: str,
    tenant_id: str,
    principal: Principal = Depends(principal_from_headers),
) -> dict:
    RBAC.enforce(principal, Permission.dataset_read)
    try:
        conn = get_connector_registry().get(tenant_id, connector_id)
    except ConnectorError:
        raise HTTPException(404, "connector not found") from None
    if not isinstance(conn, SignalConnector):
        raise HTTPException(400, "connector does not produce signals") from None
    return conn.read().model_dump()
