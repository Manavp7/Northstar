"""Post-training hook. In real mode this is where a LoRA/QLoRA fine-tune or SLM
distillation job is launched (NVFP4-quantized for deployment) against the
augmented dataset. In mock mode it returns a deterministic 'trained' artifact
descriptor so the rest of the loop (eval -> gate -> register) runs unchanged."""
from __future__ import annotations

import uuid

from libs.config import get_settings
from libs.schemas.dataset import Dataset
from libs.schemas.model import ModelArtifact, ModelStage


def post_train(dataset: Dataset, base_model: str = "weld-qc-detector") -> ModelArtifact:
    settings = get_settings()
    version_tag = uuid.uuid4().hex[:8]
    artifact = ModelArtifact(
        name=base_model,
        tenant_id=dataset.tenant_id,
        vertical=dataset.vertical,
        stage=ModelStage.none,
        trained_on_dataset_id=dataset.id,
    )
    if settings.is_real:
        # Real mode: enqueue the training job (NeMo / TAO / PEFT) here. The
        # job id + output weights would be tracked in MLflow and packaged as a
        # NIM. Left as an integration hook; raise if misconfigured.
        artifact.nim_uri = None  # set by the packaging step after training
        _enqueue_real_training(dataset, version_tag)
    else:
        artifact.nim_uri = f"nim://{dataset.tenant_id}/{base_model}:{version_tag}"
    return artifact


def _enqueue_real_training(dataset: Dataset, tag: str) -> None:
    """Placeholder for the real training launcher. Intentionally explicit so an
    operator knows exactly where to wire NeMo/TAO + packaging into a NIM."""
    # e.g. submit a Kubernetes Job / Slurm batch; poll MLflow for completion;
    # then `nim` package the resulting weights. See runbooks/airgap-update.md.
    return None
