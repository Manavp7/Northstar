"""Generation: Cosmos Predict creates synthetic frames from prompts; Cosmos
Transfer multiplies each into domain variations (lighting/weather/wear). Every
produced sample carries Provenance (generator + seed) for full reproducibility
and audit."""
from __future__ import annotations

import uuid

from libs.modeladapters import get_cosmos_predict, get_cosmos_transfer
from libs.modeladapters.cosmos import GeneratedSample
from libs.schemas.common import Provenance
from libs.schemas.dataset import Sample, SampleLabel
from libs.schemas.generation import GenerationRequest
from libs.storage import get_object_store, tenant_key

# Mock keeps the per-sample loop cheap, but huge requests would still spin a lot
# of iterations; cap the actual produced count while honoring requested ratio.
MOCK_MAX_SAMPLES = 2000


def _prompt_for(req: GenerationRequest, idx: int, defect: bool) -> str:
    if req.edge_case_prompts:
        base = req.edge_case_prompts[idx % len(req.edge_case_prompts)]
    else:
        base = f"{req.vertical} inspection frame"
    return f"{base}{' with defect' if defect else ''}"


def _generate_one(req: GenerationRequest, i: int) -> list[Sample]:
    """Produce the variants for a single seed index (one Cosmos Predict frame +
    its Transfer domain-variations). Pure per-item work so it can fan out across
    the compute runner."""
    predict = get_cosmos_predict(quality=req.quality)
    transfer = get_cosmos_transfer()
    store = get_object_store()

    defect = i % 2 == 0  # balance defect / nominal
    seed_i = req.seed + i
    gen: GeneratedSample = predict.generate(_prompt_for(req, i, defect), seed_i, defect)
    variants = [gen] + [transfer.transfer(gen, v) for v in req.transfer_variations]

    produced: list[Sample] = []
    for variant in variants:
        sid = uuid.uuid4().hex[:12]
        # Persist a descriptor blob under the tenant prefix (isolation).
        uri = store.put(
            tenant_key(req.tenant_id, "synthetic", f"{sid}.json"),
            variant.model_dump_json().encode(),
        )
        label = SampleLabel(
            classes=["defect"] if variant.defect else ["nominal"],
            annotator="cosmos-reason",
            confidence=0.0,  # filled by the reason/label step
        )
        label.boxes = []
        provenance = Provenance(
            generator=predict.model_id,
            seed=variant.seed,
            source="synthetic",
            parent_sample_id=gen.uri,
        )
        sample = Sample(
            id=sid,
            uri=uri,
            label=label,
            provenance=provenance,
            plausibility=0.0,
        )
        _FEATURES[sample.id] = variant.features
        produced.append(sample)
    return produced


def generate_samples(req: GenerationRequest) -> list[Sample]:
    """Return labeled synthetic Sample records (pre-critique). Provenance is
    attached so each can be traced back to the generator + seed. Per-seed work
    is fanned out across the compute runner (local thread pool or Ray)."""
    from libs.compute import get_compute_runner

    target = min(req.n_samples, MOCK_MAX_SAMPLES)
    batches = get_compute_runner().map(lambda i: _generate_one(req, i), range(target))
    out: list[Sample] = []
    for batch in batches:
        out.extend(batch)
    return out


# Side table of feature vectors keyed by sample id (used by realism metrics).
# Kept out of the wire schema to keep payloads small.
_FEATURES: dict[str, list[float]] = {}


def features_for(sample_ids: list[str]) -> list[list[float]]:
    return [_FEATURES[i] for i in sample_ids if i in _FEATURES]
