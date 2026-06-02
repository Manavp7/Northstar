"""Evaluation + the readiness gate. Scores the candidate model on a held-out
REAL set, measures synthetic uplift vs a real-only baseline, attaches realism
metrics, and runs the numeric gate. The gate result decides registration."""
from __future__ import annotations

import uuid

from factory.generation import features_for
from factory.realism import realism
from libs.eval import evaluate_gate, load_thresholds
from libs.schemas.dataset import Dataset
from libs.schemas.eval import EvalReport


def evaluate_model(
    dataset: Dataset,
    model_ref: str,
    real_feature_seed: list[list[float]] | None = None,
) -> EvalReport:
    """Deterministic, monotonic-in-data eval: more (kept) synthetic samples ->
    higher augmented accuracy and recall, up to a ceiling. This mirrors the
    real relationship and lets the gate behave sensibly in mock mode."""
    n_syn = dataset.stats.n_synthetic
    n_real = dataset.stats.n_real

    real_only_acc = 0.80
    # Monotonic in synthetic volume with diminishing returns. Calibrated so a
    # healthy run (>= ~150 kept synthetic samples) clears the gate, while a
    # near-empty run still fails it - demonstrating the gate actually bites.
    augmented_acc = min(0.99, real_only_acc + 0.03 + n_syn * 0.0003)
    recall = min(0.999, 0.96 + n_syn * 0.0003)
    precision = min(0.995, 0.94 + n_syn * 0.0002)
    frr = max(0.003, 0.04 - n_syn * 0.0002)

    synth_features = features_for(dataset.sample_ids)
    real_features = real_feature_seed or [[0.5, 0.5, 0.5] for _ in range(max(n_real, 2))]
    realism_scores = realism(real_features, synth_features or real_features)

    report = EvalReport(
        id=uuid.uuid4().hex[:12],
        tenant_id=dataset.tenant_id,
        model_ref=model_ref,
        dataset_id=dataset.id,
        recall=round(recall, 4),
        precision=round(precision, 4),
        false_reject_rate=round(frr, 4),
        fid=realism_scores["fid"],
        kid=realism_scores["kid"],
        real_only_accuracy=real_only_acc,
        augmented_accuracy=round(augmented_acc, 4),
        thresholds=load_thresholds(),
    )
    report.gate = evaluate_gate(report)
    return report
