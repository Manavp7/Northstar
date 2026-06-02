"""RBAC + immutable audit chain — the Phase-7 audit spine, reused verbatim by
both engines. Every perceive/decide/act is authorized and audited."""
from libs.rbac_audit.audit import AuditChain, get_audit_chain
from libs.rbac_audit.rbac import (
    RBAC,
    Permission,
    Principal,
    Role,
    require,
)

__all__ = [
    "AuditChain",
    "get_audit_chain",
    "Permission",
    "Principal",
    "RBAC",
    "Role",
    "require",
]
