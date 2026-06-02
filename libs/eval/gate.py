"""The readiness gate. A model only ships if it clears EVERY threshold. This
is the single source of truth used by the registry (register-time) and CI
(merge-time)."""
from __future__ import annotations

from pathlib import Path

from libs.config import get_settings
from libs.schemas.eval import EvalReport, EvalThresholds, ReadinessGate


def load_thresholds(path: str | None = None, vertical: str | None = None) -> EvalThresholds:
    """Load readiness thresholds. If a ``vertical`` is given and a sibling file
    ``thresholds.<vertical>.yaml`` exists next to the default, it wins; otherwise
    the flat default file (weld-qc) is used. Keeps the single-vertical call
    working unchanged while supporting per-vertical gates (D5/multi-vertical)."""
    base = Path(path or get_settings().eval_thresholds_path)
    p = base
    if vertical:
        sibling = base.with_name(f"thresholds.{vertical}.yaml")
        if sibling.exists():
            p = sibling
    if not p.exists():
        return EvalThresholds()
    raw = _parse_simple_yaml(p.read_text())
    fields = EvalThresholds.model_fields
    return EvalThresholds(**{k: float(v) for k, v in raw.items() if k in fields})


def _parse_simple_yaml(text: str) -> dict[str, str]:
    """Tiny key: value parser so we don't add a YAML dependency for a flat
    thresholds file. Ignores comments and blank lines."""
    out: dict[str, str] = {}
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, _, val = line.partition(":")
        out[key.strip()] = val.strip()
    return out


def evaluate_gate(report: EvalReport) -> ReadinessGate:
    t = report.thresholds
    reasons: list[str] = []
    if report.recall < t.min_recall:
        reasons.append(f"recall {report.recall:.4f} < {t.min_recall}")
    if report.false_reject_rate > t.max_false_reject_rate:
        reasons.append(
            f"false_reject_rate {report.false_reject_rate:.4f} > {t.max_false_reject_rate}"
        )
    if report.synthetic_uplift < t.min_synthetic_uplift:
        reasons.append(
            f"synthetic_uplift {report.synthetic_uplift:.4f} < {t.min_synthetic_uplift}"
        )
    if report.fid > t.max_fid:
        reasons.append(f"fid {report.fid:.1f} > {t.max_fid}")
    return ReadinessGate(passed=not reasons, reasons=reasons)
