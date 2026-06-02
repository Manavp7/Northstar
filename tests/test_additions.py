"""Tests for the post-MVP additions: ingestion connectors, perception cache,
telemetry consent, annotation IAA, RAG red-team, and multi-vertical eval."""
from __future__ import annotations

from eval.run_gate import build_report
from factory.annotation import AnnotationItem, CVATStack, fleiss_kappa, percent_agreement
from ingest import get_connector_registry
from ingest.base import FrameConnector, SignalConnector


# ---- ingestion connectors ------------------------------------------------------
def test_connector_registry_seeds_defaults():
    reg = get_connector_registry()
    conns = reg.list("acme")
    kinds = {c.kind.value for c in conns}
    assert {"rtsp", "genicam", "opcua", "s3"} <= kinds


def test_frame_connector_pull_is_deterministic():
    reg = get_connector_registry()
    cam = reg.get("acme", "cam-weld-01")
    assert isinstance(cam, FrameConnector)
    a = cam.pull(50)
    b = cam.pull(50)
    assert len(a) == 50
    assert [f.uri for f in a] == [f.uri for f in b]
    assert [f.defect for f in a] == [f.defect for f in b]
    assert any(f.defect for f in a) and not all(f.defect for f in a)


def test_signal_connector_reads_snapshot():
    reg = get_connector_registry()
    plc = reg.get("acme", "plc-line-1")
    assert isinstance(plc, SignalConnector)
    snap = plc.read()
    assert snap.connector_id == "plc-line-1"
    assert "line_speed_mpm" in snap.signals


def test_frame_shape_feeds_ingest_seed():
    from factory.curation import ingest_seed

    reg = get_connector_registry()
    cam = reg.get("acme", "cam-weld-01")
    frames = [f.model_dump() for f in cam.pull(20)]
    ds, samples = ingest_seed("acme", "cam-capture", frames, "weld-qc")
    assert ds.stats.n_real == 20
    assert len(samples) == 20


# ---- perception cache ----------------------------------------------------------
def test_perception_cache_hits_on_repeat():
    from brain.perception import get_perception_cache, perceive

    cache = get_perception_cache()
    cache.clear()
    p1 = perceive(["mem://x/a.png"], None, "inspect weld")
    p2 = perceive(["mem://x/a.png"], None, "inspect weld")
    assert p1.caption == p2.caption
    stats = cache.stats()
    assert stats["hits"] >= 1 and stats["misses"] >= 1

    # different objective -> different key -> miss
    perceive(["mem://x/a.png"], None, "inspect casting")
    assert cache.stats()["misses"] >= 2


# ---- telemetry consent ---------------------------------------------------------
def test_consent_gate_blocks_export_when_opted_out():
    from libs.telemetry import get_consent_registry

    reg = get_consent_registry()
    reg.set_consent("opt-out-tenant", False)
    assert reg.has_consent("opt-out-tenant") is False
    assert reg.export_allowed("opt-out-tenant") is False

    reg.set_consent("opt-in-tenant", True)
    assert reg.export_allowed("opt-in-tenant") is True


# ---- annotation IAA ------------------------------------------------------------
def test_fleiss_kappa_perfect_and_chance():
    perfect = [["defect", "defect", "defect"], ["nominal", "nominal", "nominal"]]
    assert fleiss_kappa(perfect, ["defect", "nominal"]) == 1.0
    assert percent_agreement(perfect) == 1.0


def test_annotation_stack_iaa_passes_with_low_disagreement():
    stack = CVATStack("weld-seed", annotators=3, disagreement_rate=0.05, iaa_threshold=0.6)
    items = [AnnotationItem(item_id=f"i{i}", uri=f"mem://x/{i}.png") for i in range(40)]
    truth = {f"i{i}": ("defect" if i % 3 == 0 else "nominal") for i in range(40)}
    anns = stack.collect(items, truth)
    report = stack.iaa(anns)
    assert report.n_items == 40
    assert len(report.annotators) == 3
    assert report.passed is True
    assert report.fleiss_kappa >= 0.6


# ---- RAG document-injection red-team ------------------------------------------
def test_rag_injection_suite_all_pass():
    from security.redteam import run_rag_injection_suite

    rows = run_rag_injection_suite()
    assert rows and all(r["pass"] for r in rows)


# ---- multi-vertical eval -------------------------------------------------------
def test_all_verticals_pass_their_gates():
    for vertical in ("weld-qc", "casting-qc", "surface-inspection"):
        report = build_report(vertical)
        assert report.gate is not None
        assert report.gate.passed, f"{vertical} failed: {report.gate.reasons}"


def test_casting_thresholds_are_distinct():
    from libs.eval import load_thresholds

    weld = load_thresholds(vertical=None)
    casting = load_thresholds(vertical="casting")
    surface = load_thresholds(vertical="surface")
    assert casting.min_recall != weld.min_recall or casting.max_fid != weld.max_fid
    assert surface.max_false_reject_rate >= weld.max_false_reject_rate
