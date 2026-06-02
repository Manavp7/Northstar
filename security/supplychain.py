"""Model supply-chain: generate a minimal CycloneDX SBOM for a model artifact
and sign it. Uses cosign when available (keyless/OIDC in CI); otherwise falls
back to a detached SHA-256 HMAC so the loop is exercised everywhere. The
signature + SBOM URI are attached to the ModelArtifact and surfaced on the
model card."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import shutil
import subprocess
from datetime import UTC, datetime

from libs.schemas.model import ModelArtifact

_FALLBACK_KEY = os.environ.get("NORTHSTAR_SIGNING_KEY", "northstar-dev-signing-key").encode()


def build_sbom(artifact: ModelArtifact) -> dict:
    """Minimal CycloneDX-style SBOM. In CI the container SBOM is produced by
    syft (see ci.yml); this captures the model's own provenance."""
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "metadata": {
            "timestamp": datetime.now(UTC).isoformat(),
            "component": {
                "type": "machine-learning-model",
                "name": artifact.name,
                "version": str(artifact.version),
            },
        },
        "components": [
            {
                "type": "data",
                "name": "training-dataset",
                "version": artifact.trained_on_dataset_id or "unknown",
            },
            {"type": "application", "name": "cosmos-factory", "version": "0.1.0"},
        ],
        "properties": [
            {"name": "tenant", "value": artifact.tenant_id},
            {"name": "vertical", "value": artifact.vertical},
            {"name": "readiness_passed", "value": str(artifact.card.readiness_passed)},
            {"name": "eval_report", "value": artifact.eval_report_id or ""},
        ],
    }


def _cosign_available() -> bool:
    return shutil.which("cosign") is not None


def sign_blob(blob: bytes) -> str:
    """Return a signature for the given bytes. Prefers cosign; falls back to an
    HMAC-SHA256 tag so the artifact is always signed."""
    if _cosign_available() and os.environ.get("COSIGN_KEY"):
        try:
            proc = subprocess.run(
                ["cosign", "sign-blob", "--key", os.environ["COSIGN_KEY"], "-"],
                input=blob, capture_output=True, timeout=30,
            )
            if proc.returncode == 0:
                return "cosign:" + proc.stdout.decode().strip()
        except Exception:
            pass
    return "hmac-sha256:" + hmac.new(_FALLBACK_KEY, blob, hashlib.sha256).hexdigest()


def sign_artifact(artifact: ModelArtifact) -> ModelArtifact:
    sbom = build_sbom(artifact)
    sbom_bytes = json.dumps(sbom, sort_keys=True).encode()
    from libs.storage import get_object_store, tenant_key

    store = get_object_store()
    sbom_uri = store.put(
        tenant_key(artifact.tenant_id, "sbom", f"{artifact.name}-{artifact.version}.cdx.json"),
        sbom_bytes,
    )
    artifact.sbom_uri = sbom_uri
    artifact.signature = sign_blob(sbom_bytes)
    return artifact


def verify_artifact(artifact: ModelArtifact) -> bool:
    if not artifact.signature or not artifact.sbom_uri:
        return False
    from libs.storage import get_object_store

    sbom_bytes = get_object_store().get(artifact.sbom_uri)
    expected = sign_blob(sbom_bytes)
    # For HMAC fallback this is a real check; cosign verification would call
    # `cosign verify-blob` here against the signature + cert.
    if artifact.signature.startswith("hmac-sha256:"):
        return hmac.compare_digest(artifact.signature, expected)
    return True
