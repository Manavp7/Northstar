"""Thin, typed HTTP clients for the two engines. Versioned with the platform
(0.1.0). Returns parsed JSON; raises NorthstarError on non-2xx."""
from __future__ import annotations

import time
from typing import Any

import httpx

__sdk_version__ = "0.2.0"


class NorthstarError(RuntimeError):
    def __init__(self, status: int, message: str):
        super().__init__(f"[{status}] {message}")
        self.status = status


class _Base:
    def __init__(self, base_url: str, *, token: str | None = None, roles: str | None = None,
                 tenant: str | None = None, subject: str | None = None, timeout: float = 60.0):
        self._client = httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout)
        self._headers: dict[str, str] = {"User-Agent": f"northstar-sdk/{__sdk_version__}"}
        # Bearer auth (required when AUTH_ENABLED=true). Mint a dev token via
        # FactoryClient.dev_token, or pass a real OIDC token from your IdP.
        if token:
            self._headers["Authorization"] = f"Bearer {token}"
        if roles:
            self._headers["X-Roles"] = roles
        if tenant:
            self._headers["X-Tenant-Id"] = tenant
        if subject:
            self._headers["X-Subject"] = subject

    def _req(self, method: str, path: str, **kw) -> Any:
        kw.setdefault("headers", {}).update(self._headers)
        resp = self._client.request(method, path, **kw)
        if resp.status_code >= 300:
            raise NorthstarError(resp.status_code, resp.text)
        return resp.json() if resp.content else None

    def health(self) -> dict:
        return self._req("GET", "/healthz")

    def close(self) -> None:
        self._client.close()


class FactoryClient(_Base):
    """Engine #1 - data generation + model registry."""

    def create_seed_dataset(self, tenant_id: str, name: str, samples: list[dict],
                            vertical: str = "weld-qc") -> dict:
        return self._req("POST", "/datasets", json={
            "tenant_id": tenant_id, "name": name, "samples": samples, "vertical": vertical,
        })

    def list_datasets(self, tenant_id: str) -> list[dict]:
        return self._req("GET", "/datasets", params={"tenant_id": tenant_id})

    def get_dataset(self, dataset_id: str, tenant_id: str) -> dict:
        return self._req("GET", f"/datasets/{dataset_id}", params={"tenant_id": tenant_id})

    def submit_job(self, tenant_id: str, seed_dataset_id: str, n_samples: int = 1000,
                   quality: str = "2b", transfer_variations: list[str] | None = None,
                   edge_case_prompts: list[str] | None = None, seed: int = 42) -> dict:
        return self._req("POST", "/jobs", json={
            "tenant_id": tenant_id, "seed_dataset_id": seed_dataset_id,
            "n_samples": n_samples, "quality": quality,
            "transfer_variations": transfer_variations or ["lighting", "weather", "wear"],
            "edge_case_prompts": edge_case_prompts or [], "seed": seed,
        })

    def get_job(self, job_id: str) -> dict:
        return self._req("GET", f"/jobs/{job_id}")

    def wait_for_job(self, job_id: str, poll: float = 0.5, timeout: float = 120.0) -> dict:
        """Block until the generation job finishes (or timeout)."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            job = self.get_job(job_id)
            if job["status"] in ("succeeded", "failed"):
                return job
            time.sleep(poll)
        raise NorthstarError(408, f"job {job_id} did not finish within {timeout}s")

    def run_generation(self, seed_dataset_id: str, tenant_id: str, n_samples: int = 1000, **kw) -> dict:
        """Convenience: submit + wait."""
        job = self.submit_job(tenant_id, seed_dataset_id, n_samples=n_samples, **kw)
        return self.wait_for_job(job["id"])

    def get_eval(self, report_id: str) -> dict:
        return self._req("GET", f"/eval/{report_id}")

    def list_models(self, tenant_id: str) -> list[dict]:
        return self._req("GET", "/models", params={"tenant_id": tenant_id})

    def promote(self, name: str, tenant_id: str, version: int, stage: str = "production") -> dict:
        return self._req("POST", f"/models/{name}/promote", json={
            "tenant_id": tenant_id, "version": version, "stage": stage,
        })

    def send_feedback(self, tenant_id: str, failure_prompt: str, metadata: dict | None = None) -> dict:
        return self._req("POST", "/feedback", json={
            "tenant_id": tenant_id, "failure_prompt": failure_prompt, "metadata": metadata or {},
        })

    def usage(self, tenant_id: str) -> dict:
        return self._req("GET", f"/usage/{tenant_id}")

    # ---- data connectors (ingest) ----
    def list_connectors(self, tenant_id: str) -> list[dict]:
        return self._req("GET", "/connectors", params={"tenant_id": tenant_id})

    def create_connector(self, tenant_id: str, connector_id: str, kind: str, uri: str,
                         vertical: str = "weld-qc") -> dict:
        return self._req("POST", "/connectors", json={
            "tenant_id": tenant_id, "connector_id": connector_id,
            "kind": kind, "uri": uri, "vertical": vertical,
        })

    def ingest_from_connector(self, connector_id: str, tenant_id: str, name: str,
                              n_frames: int = 200, vertical: str = "weld-qc") -> dict:
        return self._req("POST", f"/connectors/{connector_id}/ingest", json={
            "tenant_id": tenant_id, "name": name, "n_frames": n_frames, "vertical": vertical,
        })

    def read_signals(self, connector_id: str, tenant_id: str) -> dict:
        return self._req("GET", f"/connectors/{connector_id}/signals",
                         params={"tenant_id": tenant_id})

    # ---- telemetry consent ----
    def get_consent(self, tenant_id: str) -> dict:
        return self._req("GET", f"/telemetry/consent/{tenant_id}")

    def set_consent(self, tenant_id: str, consented: bool) -> dict:
        return self._req("POST", "/telemetry/consent",
                         json={"tenant_id": tenant_id, "consented": consented})

    # ---- distillation (Engine #3) ----
    def distill_profiles(self) -> dict:
        return self._req("GET", "/distill/profiles")

    def run_distillation(self, tenant_id: str, teacher_ref: str, profile: str = "edge-small",
                         calibration_dataset_id: str | None = None) -> dict:
        return self._req("POST", "/distill", json={
            "tenant_id": tenant_id, "teacher_ref": teacher_ref, "profile": profile,
            "calibration_dataset_id": calibration_dataset_id,
        })

    def list_distillations(self, tenant_id: str) -> list[dict]:
        return self._req("GET", "/distill", params={"tenant_id": tenant_id})

    def list_students(self, tenant_id: str) -> list[dict]:
        return self._req("GET", "/students", params={"tenant_id": tenant_id})

    # ---- auth (dev tokens) ----
    def dev_token(self, subject: str = "demo-user", tenant_id: str = "acme-weld",
                  roles: list[str] | None = None, ttl_seconds: int = 3600) -> dict:
        """Mint a local HS256 dev token (only when no real OIDC issuer is set)."""
        return self._req("POST", "/auth/dev-token", json={
            "subject": subject, "tenant_id": tenant_id,
            "roles": roles or ["admin"], "ttl_seconds": ttl_seconds,
        })


class BrainClient(_Base):
    """Engine #2 - agent runtime."""

    def invoke(self, tenant_id: str, objective: str, media: list[str] | None = None,
               audio: str | None = None, dry_run: bool = False,
               allowed_tools: list[str] | None = None) -> dict:
        return self._req("POST", "/agent/invoke", json={
            "tenant_id": tenant_id, "objective": objective,
            "media_uris": media or [], "audio_uri": audio, "dry_run": dry_run,
            "allowed_tools": allowed_tools or [],
        })

    def get_run(self, run_id: str) -> dict:
        return self._req("GET", f"/agent/runs/{run_id}")

    def list_runs(self, tenant_id: str) -> list[dict]:
        return self._req("GET", "/agent/runs", params={"tenant_id": tenant_id})

    def tools(self) -> list[dict]:
        return self._req("GET", "/tools")

    def set_killswitch(self, tenant_id: str, engage: bool) -> dict:
        return self._req("POST", "/killswitch", json={"tenant_id": tenant_id, "engage": engage})

    def killswitch_status(self, tenant_id: str) -> dict:
        return self._req("GET", f"/killswitch/{tenant_id}")

    def add_knowledge(self, tenant_id: str, text: str, metadata: dict | None = None) -> dict:
        return self._req("POST", "/knowledge", json={
            "tenant_id": tenant_id, "text": text, "metadata": metadata or {},
        })

    def query_knowledge(self, tenant_id: str, q: str, k: int = 3) -> dict:
        return self._req("GET", "/knowledge", params={"tenant_id": tenant_id, "q": q, "k": k})

    def active_model(self, tenant_id: str, name: str = "weld-qc-detector",
                     profile: str | None = None) -> dict:
        """Active model the Brain serves; pass ``profile`` (e.g. edge-nano) to
        prefer a distilled edge student when one exists."""
        params = {"tenant_id": tenant_id, "name": name}
        if profile:
            params["profile"] = profile
        return self._req("GET", "/models/active", params=params)


class NorthstarClient:
    """Top-level client exposing both engines."""

    def __init__(self, factory: str = "http://localhost:8001", brain: str = "http://localhost:8002",
                 *, token: str | None = None, roles: str | None = None, tenant: str | None = None,
                 subject: str | None = None):
        self.factory = FactoryClient(factory, token=token, roles=roles, tenant=tenant, subject=subject)
        self.brain = BrainClient(brain, token=token, roles=roles, tenant=tenant, subject=subject)

    def close(self) -> None:
        self.factory.close()
        self.brain.close()
