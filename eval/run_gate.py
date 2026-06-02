"""Eval-as-gate. Loads the held-out REAL fixtures, scores the candidate model,
builds an EvalReport, and runs the readiness gate. Exit code 1 (CI fails) if
any vertical's model is not production-ready. This is the merge-blocking check.

Runs every configured vertical (weld-qc, casting-qc, surface-inspection); each
has its own held-out set and its own thresholds file."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from libs.eval import detection_metrics, evaluate_gate, fid, kid, load_thresholds, synthetic_uplift
from libs.schemas.eval import EvalReport

HELDOUT_DIR = Path(__file__).parent / "heldout"

# vertical -> (held-out fixture, thresholds vertical key, candidate model name)
VERTICALS = {
    "weld-qc": ("weld_qc.json", None, "weld-qc-detector"),
    "casting-qc": ("casting_qc.json", "casting", "casting-qc-detector"),
    "surface-inspection": ("surface_inspection.json", "surface", "surface-inspection-detector"),
}


def _features(mean: list[float], seed: int, n: int = 64) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.normal(loc=mean, scale=0.05, size=(n, len(mean)))


def build_report(vertical: str = "weld-qc", model_ref: str | None = None) -> EvalReport:
    fixture, thresh_key, model_name = VERTICALS[vertical]
    data = json.loads((HELDOUT_DIR / fixture).read_text())
    det = detection_metrics(data["y_true"], data["candidate_y_pred"])
    real_only = detection_metrics(data["y_true"], data["real_only_y_pred"])

    real_feats = _features(data["real_features_mean"], seed=1)
    synth_feats = _features(data["synth_features_mean"], seed=2)

    report = EvalReport(
        id=f"evalgate-{vertical}",
        tenant_id="ci",
        model_ref=model_ref or f"{model_name}:candidate",
        dataset_id=data["vertical"],
        recall=det["recall"],
        precision=det["precision"],
        false_reject_rate=det["false_reject_rate"],
        fid=fid(real_feats, synth_feats),
        kid=kid(real_feats, synth_feats),
        real_only_accuracy=real_only["accuracy"],
        augmented_accuracy=det["accuracy"],
        thresholds=load_thresholds(vertical=thresh_key),
    )
    report.gate = evaluate_gate(report)
    return report


def _print_report(report: EvalReport) -> None:
    t = report.thresholds
    print(f"== eval-as-gate: {report.dataset_id} ==")
    print(f"  model:            {report.model_ref}")
    print(f"  recall:           {report.recall}  (>= {t.min_recall})")
    print(f"  false_reject:     {report.false_reject_rate}  (<= {t.max_false_reject_rate})")
    print(
        f"  synthetic_uplift: {synthetic_uplift(report.real_only_accuracy, report.augmented_accuracy)}  "
        f"(>= {t.min_synthetic_uplift})"
    )
    print(f"  fid:              {report.fid}  (<= {t.max_fid})")
    if report.gate and report.gate.passed:
        print("  RESULT: PASS — model is production-ready.")
    else:
        print("  RESULT: FAIL")
        for r in (report.gate.reasons if report.gate else ["no gate computed"]):
            print(f"    - {r}")


def run(verticals: list[str] | None = None) -> bool:
    verticals = verticals or list(VERTICALS)
    all_pass = True
    for v in verticals:
        report = build_report(v)
        _print_report(report)
        all_pass = all_pass and bool(report.gate and report.gate.passed)
    print("\nOVERALL:", "PASS" if all_pass else "FAIL")
    return all_pass


if __name__ == "__main__":
    selected = sys.argv[1:] or None
    sys.exit(0 if run(selected) else 1)
