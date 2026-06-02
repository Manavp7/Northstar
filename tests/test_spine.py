import pytest

from libs.rbac_audit import RBAC, Permission, Principal, Role
from libs.rbac_audit.audit import AuditChain
from libs.rbac_audit.rbac import AuthorizationError
from libs.registry import ModelRegistry
from libs.schemas.model import ModelArtifact


def test_audit_chain_verifies_and_detects_tampering():
    chain = AuditChain(path=None)
    chain.record(tenant_id="t", action="a")
    chain.record(tenant_id="t", action="b")
    assert chain.verify() is True
    # tamper with a recorded event -> chain must break
    chain._events[0].action = "mutated"
    assert chain.verify() is False


def test_rbac_enforced_when_auth_enabled(monkeypatch):
    from libs import config

    config.get_settings.cache_clear()
    monkeypatch.setenv("AUTH_ENABLED", "true")
    config.get_settings.cache_clear()
    viewer = Principal(roles=[Role.viewer])
    assert RBAC.check(viewer, Permission.dataset_read) is True
    assert RBAC.check(viewer, Permission.model_register) is False
    with pytest.raises(AuthorizationError):
        RBAC.enforce(viewer, Permission.model_register)
    config.get_settings.cache_clear()


def test_registry_refuses_ungated_model():
    reg = ModelRegistry()
    art = ModelArtifact(name="m", tenant_id="t")
    with pytest.raises(ValueError):
        reg.register(art, gate_passed=False)
    reg.register(art, gate_passed=True)
    assert reg.get("m").version == 1
