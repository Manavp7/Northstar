from eval.run_gate import build_report, run
from libs.eval import evaluate_gate
from libs.schemas.eval import EvalReport, EvalThresholds


def test_eval_gate_passes_on_fixture():
    assert run() is True
    report = build_report()
    assert report.gate.passed
    assert report.recall >= report.thresholds.min_recall


def test_gate_blocks_bad_model():
    bad = EvalReport(
        id="x", tenant_id="t", model_ref="m:1", dataset_id="d",
        recall=0.90, precision=0.9, false_reject_rate=0.10,
        real_only_accuracy=0.8, augmented_accuracy=0.78,  # negative uplift
        fid=80.0, thresholds=EvalThresholds(),
    )
    gate = evaluate_gate(bad)
    assert not gate.passed
    assert any("recall" in r for r in gate.reasons)
    assert any("false_reject_rate" in r for r in gate.reasons)
    assert any("synthetic_uplift" in r for r in gate.reasons)
    assert any("fid" in r for r in gate.reasons)
