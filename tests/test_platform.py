"""Tests for the platform-hardening tier: secrets, auth/JWT, compute runner,
RAG memory backend selection, and the distillation engine (Engine #3)."""
from __future__ import annotations

import json

import pytest

from libs.config import get_settings


# ---- secrets provider ----------------------------------------------------------
def test_secret_env_backend(monkeypatch):
    from libs.secrets import get_secret_provider

    monkeypatch.setenv("NS_TEST_SECRET", "s3cr3t")
    get_secret_provider.cache_clear()
    try:
        assert get_secret_provider().get("NS_TEST_SECRET") == "s3cr3t"
        assert get_secret_provider().get("NS_MISSING", "fallback") == "fallback"
    finally:
        get_secret_provider.cache_clear()


def test_secret_file_backend(monkeypatch, tmp_path):
    from libs.secrets import get_secret_provider

    secrets_file = tmp_path / "secrets.json"
    secrets_file.write_text(json.dumps({"DB_PASSWORD": "from-file"}))
    monkeypatch.setenv("SECRETS_BACKEND", "file")
    monkeypatch.setenv("SECRETS_FILE", str(secrets_file))
    get_settings.cache_clear()
    get_secret_provider.cache_clear()
    try:
        p = get_secret_provider()
        assert p.get("DB_PASSWORD") == "from-file"
        # falls back to env for keys not in the file
        monkeypatch.setenv("ONLY_IN_ENV", "envval")
        assert p.get("ONLY_IN_ENV") == "envval"
    finally:
        get_settings.cache_clear()
        get_secret_provider.cache_clear()


# ---- auth / JWT ----------------------------------------------------------------
def test_dev_token_roundtrip_and_principal():
    from libs.auth import issue_dev_token, principal_from_token, verify_token

    tok = issue_dev_token("alice", "acme", ["ml_engineer"])
    claims = verify_token(tok)
    assert claims["sub"] == "alice" and claims["tid"] == "acme"
    p = principal_from_token(tok)
    assert p.subject == "alice" and p.tenant_id == "acme"
    assert [r.value for r in p.roles] == ["ml_engineer"]


def test_token_expiry_and_tamper():
    from libs.auth import AuthError, issue_dev_token, verify_token

    expired = issue_dev_token("bob", "acme", ["viewer"], ttl_seconds=-10)
    with pytest.raises(AuthError):
        verify_token(expired)

    good = issue_dev_token("bob", "acme", ["viewer"])
    head, payload, _sig = good.split(".")
    tampered = f"{head}.{payload}.AAAAAAAAAAAAAAAAAAAAAAAAAAA"
    with pytest.raises(AuthError):
        verify_token(tampered)


def test_api_enforces_bearer_when_auth_enabled(monkeypatch):
    from fastapi.testclient import TestClient

    from factory.api.main import app
    from libs.auth import issue_dev_token

    monkeypatch.setenv("AUTH_ENABLED", "true")
    get_settings.cache_clear()
    try:
        client = TestClient(app)
        # no token -> 401
        assert client.get("/datasets", params={"tenant_id": "t"}).status_code == 401
        # valid admin token -> authorized
        tok = issue_dev_token("svc", "t", ["admin"])
        ok = client.get("/datasets", params={"tenant_id": "t"}, headers={"Authorization": f"Bearer {tok}"})
        assert ok.status_code == 200
        # a viewer token is rejected from a write route (RBAC enforced)
        viewer = issue_dev_token("v", "t", ["viewer"])
        denied = client.post(
            "/distill",
            json={"tenant_id": "t", "teacher_ref": "nope", "profile": "edge-small"},
            headers={"Authorization": f"Bearer {viewer}"},
        )
        assert denied.status_code == 403
    finally:
        monkeypatch.delenv("AUTH_ENABLED", raising=False)
        get_settings.cache_clear()


# ---- compute runner ------------------------------------------------------------
def test_compute_runner_local_map_preserves_order():
    from libs.compute import get_compute_runner

    r = get_compute_runner()
    assert r.info()["backend"] == "local"
    assert r.map(lambda x: x * x, [1, 2, 3, 4, 5]) == [1, 4, 9, 16, 25]
    assert r.map(lambda x: x, []) == []
    assert r.submit(lambda a, b: a + b, 2, 3) == 5


# ---- memory backend ------------------------------------------------------------
def test_memory_defaults_to_in_memory_and_retrieves():
    from brain.memory import MemoryStore

    store = MemoryStore()
    assert store.backend.name == "memory"
    store.add("tA", "halt the line on porosity defects", {"src": "SOP"})
    store.add("tA", "lubricate the gearbox weekly", {"src": "MAINT"})
    # tenant isolation
    assert store.query("tB", "porosity") == []
    top = store.query("tA", "porosity defect", k=1)
    assert top and "porosity" in top[0]["text"]


# ---- distillation engine (#3) --------------------------------------------------
def _register_teacher(name: str):
    from libs.registry import get_registry
    from libs.schemas.model import ModelArtifact, ModelCard

    art = ModelArtifact(name=name, tenant_id="acme", vertical="weld-qc", card=ModelCard(readiness_passed=True))
    return get_registry().register(art, gate_passed=True)


def test_distill_produces_gated_student():
    from distill import DistillRequest, SizeProfile, get_distill_service

    teacher = _register_teacher("distill-teacher-a")
    svc = get_distill_service()
    rep = svc.distill(DistillRequest(tenant_id="acme", teacher_ref=teacher.name, profile=SizeProfile.edge_small))
    assert rep.passed is True
    assert rep.retention >= rep.min_retention
    assert rep.student_recall <= rep.teacher_recall
    assert rep.latency_speedup > 1.0
    assert rep.student_params_m < rep.teacher_params_m
    # the student is registered + signed
    students = svc.list_students("acme")
    assert any(s.name == "distill-teacher-a-edge-small" for s in students)
    assert all(s.signature for s in students if s.name.startswith("distill-teacher-a"))


def test_distill_all_profiles_register_students():
    from distill import DistillRequest, SizeProfile, get_distill_service

    teacher = _register_teacher("distill-teacher-b")
    svc = get_distill_service()
    for prof in (SizeProfile.edge_nano, SizeProfile.edge_small, SizeProfile.edge_balanced):
        rep = svc.distill(DistillRequest(tenant_id="acme", teacher_ref=teacher.name, profile=prof))
        assert rep.passed, f"{prof.value} failed: {rep.reasons}"
    refs = {s.name for s in svc.list_students("acme")}
    assert {
        "distill-teacher-b-edge-nano",
        "distill-teacher-b-edge-small",
        "distill-teacher-b-edge-balanced",
    } <= refs
