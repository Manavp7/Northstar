"""Curation: register a small real, labeled seed set and prepare it for
generation. Dedups by URI and records class balance so generation can target
the under-represented (rare-defect) classes."""
from __future__ import annotations

import uuid

from libs.schemas.common import Provenance
from libs.schemas.dataset import Dataset, DatasetKind, DatasetStats, Sample, SampleLabel
from libs.storage import get_object_store, tenant_key


def ingest_seed(
    tenant_id: str,
    name: str,
    raw_samples: list[dict],
    vertical: str = "weld-qc",
) -> Dataset:
    """raw_samples: [{"uri"|"bytes", "classes": [...], "defect": bool}]."""
    store = get_object_store()
    seen_uris: set[str] = set()
    sample_ids: list[str] = []
    class_counts: dict[str, int] = {}
    samples: list[Sample] = []

    for raw in raw_samples:
        uri = raw.get("uri")
        if "bytes" in raw and not uri:
            sid_tmp = uuid.uuid4().hex[:12]
            uri = store.put(tenant_key(tenant_id, "seed", f"{sid_tmp}.bin"), raw["bytes"])
        if not uri or uri in seen_uris:  # dedup
            continue
        seen_uris.add(uri)
        sid = uuid.uuid4().hex[:12]
        classes = raw.get("classes") or (["defect"] if raw.get("defect") else ["nominal"])
        for c in classes:
            class_counts[c] = class_counts.get(c, 0) + 1
        samples.append(
            Sample(
                id=sid,
                uri=uri,
                label=SampleLabel(classes=classes, annotator="human"),
                provenance=Provenance(generator="human-capture", seed=0, source="real"),
            )
        )
        sample_ids.append(sid)

    dataset = Dataset(
        id=uuid.uuid4().hex[:12],
        tenant_id=tenant_id,
        name=name,
        kind=DatasetKind.real,
        vertical=vertical,
        sample_ids=sample_ids,
        stats=DatasetStats(n_real=len(sample_ids), class_counts=class_counts),
    )
    return dataset, samples


def rarest_classes(dataset: Dataset) -> list[str]:
    """Classes generation should over-sample (long-tail edge cases)."""
    counts = dataset.stats.class_counts
    if not counts:
        return ["defect"]
    return sorted(counts, key=lambda c: counts[c])
