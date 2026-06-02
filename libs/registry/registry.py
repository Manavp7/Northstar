from __future__ import annotations

import threading
from functools import lru_cache

from libs.config import get_settings
from libs.schemas.model import ModelArtifact, ModelStage


class ModelRegistry:
    """Versioned model store. Registration REFUSES models whose eval gate did
    not pass — the readiness gate is enforced here, not just in CI."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._by_name: dict[str, list[ModelArtifact]] = {}
        self._mlflow = self._maybe_mlflow()

    @staticmethod
    def _maybe_mlflow():
        uri = get_settings().mlflow_tracking_uri
        if not uri:
            return None
        try:  # lazy: mlflow is an optional dependency
            import mlflow

            mlflow.set_tracking_uri(uri)
            return mlflow
        except Exception:
            return None

    def register(
        self, artifact: ModelArtifact, *, gate_passed: bool
    ) -> ModelArtifact:
        if not gate_passed:
            raise ValueError(
                f"Refusing to register {artifact.name}: eval readiness gate failed"
            )
        with self._lock:
            versions = self._by_name.setdefault(artifact.name, [])
            artifact.version = len(versions) + 1
            artifact.stage = ModelStage.staging
            if not artifact.nim_uri:
                artifact.nim_uri = (
                    f"nim://{artifact.tenant_id}/{artifact.name}:{artifact.version}"
                )
            versions.append(artifact)
            if self._mlflow:
                self._log_mlflow(artifact)
            return artifact

    def _log_mlflow(self, artifact: ModelArtifact) -> None:
        try:
            with self._mlflow.start_run(run_name=artifact.ref):
                self._mlflow.log_params(
                    {
                        "tenant": artifact.tenant_id,
                        "vertical": artifact.vertical,
                        "nim_uri": artifact.nim_uri,
                    }
                )
                self._mlflow.set_tag("readiness_passed", artifact.card.readiness_passed)
        except Exception:
            pass  # registry stays authoritative even if tracking hiccups

    def promote(self, name: str, version: int, stage: ModelStage) -> ModelArtifact:
        with self._lock:
            art = self._get(name, version)
            if stage == ModelStage.production:
                for other in self._by_name[name]:
                    if other.stage == ModelStage.production:
                        other.stage = ModelStage.archived
            art.stage = stage
            return art

    def _get(self, name: str, version: int) -> ModelArtifact:
        for a in self._by_name.get(name, []):
            if a.version == version:
                return a
        raise KeyError(f"{name}:{version} not found")

    def get(self, name: str, version: int | None = None) -> ModelArtifact:
        versions = self._by_name.get(name, [])
        if not versions:
            raise KeyError(f"{name} not found")
        if version is None:
            return versions[-1]
        return self._get(name, version)

    def production(self, name: str) -> ModelArtifact | None:
        for a in reversed(self._by_name.get(name, [])):
            if a.stage == ModelStage.production:
                return a
        return None

    def list(self, tenant_id: str | None = None) -> list[ModelArtifact]:
        out: list[ModelArtifact] = []
        for versions in self._by_name.values():
            out.extend(versions)
        if tenant_id:
            out = [a for a in out if a.tenant_id == tenant_id]
        return out


@lru_cache
def get_registry() -> ModelRegistry:
    return ModelRegistry()
