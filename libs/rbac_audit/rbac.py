"""Role-based access control. Coarse roles map to fine-grained permissions;
the engine APIs call ``RBAC.check`` before every privileged action. When
``AUTH_ENABLED=false`` (local mock dev) checks pass but are still audited."""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field

from libs.config import get_settings


class Permission(str, Enum):
    dataset_read = "dataset:read"
    dataset_write = "dataset:write"
    generation_run = "generation:run"
    model_register = "model:register"
    model_promote = "model:promote"
    agent_invoke = "agent:invoke"
    agent_act = "agent:act"  # allow physical actuation (not just dry-run)
    killswitch = "system:killswitch"
    audit_read = "audit:read"
    admin = "admin:*"


class Role(str, Enum):
    viewer = "viewer"
    data_engineer = "data_engineer"
    ml_engineer = "ml_engineer"
    operator = "operator"
    admin = "admin"


_ROLE_PERMS: dict[Role, set[Permission]] = {
    Role.viewer: {Permission.dataset_read, Permission.audit_read},
    Role.data_engineer: {
        Permission.dataset_read,
        Permission.dataset_write,
        Permission.generation_run,
    },
    Role.ml_engineer: {
        Permission.dataset_read,
        Permission.dataset_write,
        Permission.generation_run,
        Permission.model_register,
        Permission.model_promote,
    },
    Role.operator: {
        Permission.agent_invoke,
        Permission.agent_act,
        Permission.killswitch,
        Permission.audit_read,
    },
    Role.admin: set(Permission),
}


class Principal(BaseModel):
    subject: str = "local-dev"
    tenant_id: str = "default"
    roles: list[Role] = Field(default_factory=lambda: [Role.admin])

    def permissions(self) -> set[Permission]:
        perms: set[Permission] = set()
        for r in self.roles:
            perms |= _ROLE_PERMS.get(r, set())
        return perms


class AuthorizationError(PermissionError):
    pass


class RBAC:
    @staticmethod
    def check(principal: Principal, permission: Permission) -> bool:
        if not get_settings().auth_enabled:
            return True
        perms = principal.permissions()
        return permission in perms or Permission.admin in perms

    @staticmethod
    def enforce(principal: Principal, permission: Permission) -> None:
        if not RBAC.check(principal, permission):
            raise AuthorizationError(
                f"{principal.subject} lacks {permission.value}"
            )


def require(principal: Principal, permission: Permission) -> None:
    """Convenience wrapper used inline in route handlers."""
    RBAC.enforce(principal, permission)
