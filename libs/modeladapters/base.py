"""Adapter base: one interface per model, two backends selected by
``NORTHSTAR_MODE``. Mock = deterministic fixtures (runs anywhere). NIM = HTTP
to an NVIDIA NIM microservice on a GPU. Swapping is a single env flag."""
from __future__ import annotations

import hashlib
from enum import Enum

import numpy as np
from tenacity import retry, stop_after_attempt, wait_exponential

from libs.config import Mode, get_settings


class Backend(str, Enum):
    mock = "mock"
    nim = "nim"


class AdapterError(RuntimeError):
    pass


def seeded_rng(*parts: object) -> np.random.Generator:
    """Deterministic RNG keyed on inputs so mock outputs are reproducible —
    same prompt + seed always yields the same synthetic result."""
    blob = "|".join(str(p) for p in parts).encode()
    seed = int.from_bytes(hashlib.sha256(blob).digest()[:8], "big")
    return np.random.default_rng(seed)


def feature_vector(*parts: object, dim: int = 3) -> list[float]:
    """A small deterministic embedding stand-in. In real mode the NIM returns
    true features; the downstream math (FID/KID, RAG) is identical either way."""
    rng = seeded_rng(*parts)
    return [round(float(x), 4) for x in rng.normal(0.5, 0.05, size=dim)]


class Adapter:
    """Base for every model adapter. Holds the model id + NIM endpoint and the
    resolved backend."""

    model_id: str = "base"

    def __init__(self, endpoint: str | None = None, backend: Backend | None = None):
        s = get_settings()
        self.endpoint = endpoint
        self.api_key = s.nvidia_api_key
        if backend is not None:
            self.backend = backend
        else:
            self.backend = Backend.nim if s.mode == Mode.real else Backend.mock

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.2, max=2))
    def _post(self, path: str, payload: dict) -> dict:
        """POST to the NIM endpoint with retries. Imported lazily so mock mode
        never requires httpx network access."""
        import httpx

        if not self.endpoint:
            raise AdapterError(f"{self.model_id}: no NIM endpoint configured")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        url = self.endpoint.rstrip("/") + path
        resp = httpx.post(url, json=payload, headers=headers, timeout=120)
        resp.raise_for_status()
        return resp.json()

    def health(self) -> dict:
        if self.backend == Backend.mock:
            return {"model": self.model_id, "backend": "mock", "ready": True}
        try:
            import httpx

            r = httpx.get(self.endpoint.rstrip("/") + "/health/ready", timeout=10)
            return {"model": self.model_id, "backend": "nim", "ready": r.status_code == 200}
        except Exception as e:  # noqa: BLE001
            return {"model": self.model_id, "backend": "nim", "ready": False, "error": str(e)}
