"""Auto-generate the governance model card / datasheet from the training
dataset stats and eval report (D3.1). Regulated buyers require these."""
from __future__ import annotations

from libs.schemas.dataset import Dataset
from libs.schemas.eval import EvalReport
from libs.schemas.model import ModelCard


def build_model_card(dataset: Dataset, report: EvalReport) -> ModelCard:
    n_real = dataset.stats.n_real
    n_syn = dataset.stats.n_synthetic
    ratio = f"{n_syn}:{n_real}" if n_real else f"{n_syn}:0"
    gate_ok = bool(report.gate and report.gate.passed)
    eval_summary = (
        f"recall={report.recall:.4f}, precision={report.precision:.4f}, "
        f"FRR={report.false_reject_rate:.4f}, FID={report.fid:.1f}, "
        f"synthetic_uplift={report.synthetic_uplift:+.4f}"
    )
    return ModelCard(
        intended_use=f"{dataset.vertical} visual QC defect detection",
        training_data=(
            f"{dataset.stats.total} samples ({n_real} real + {n_syn} synthetic), "
            f"dataset '{dataset.name}' v{dataset.version}"
        ),
        eval_summary=eval_summary,
        readiness_passed=gate_ok,
        synthetic_to_real_ratio=ratio,
    )
