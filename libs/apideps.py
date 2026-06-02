"""Shared FastAPI helpers used by both engines: principal extraction from
headers + a metrics endpoint. Keeps RBAC/audit wiring identical across APIs."""
from __future__ import annotations

from fastapi import Header, HTTPException
from fastapi.responses import Response

from libs.config import get_settings
from libs.rbac_audit import Principal, Role
from libs.telemetry import metrics_response


def principal_from_headers(
    x_subject: str | None = Header(default=None),
    x_tenant_id: str | None = Header(default=None),
    x_roles: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> Principal:
    """Build the caller principal.

    With ``AUTH_ENABLED=true`` a verified ``Authorization: Bearer <jwt>`` is
    required and its claims (subject, tenant, roles) win — this is the appliance
    path (dev HS256 tokens or real OIDC RS256). With auth disabled (local mock
    dev) the X- headers flow through for audit, defaulting to admin for a
    frictionless loop."""
    settings = get_settings()
    if settings.auth_enabled:
        from libs.auth import AuthError, principal_from_token

        if not authorization or not authorization.lower().startswith("bearer "):
            raise HTTPException(status_code=401, detail="missing bearer token")
        token = authorization.split(" ", 1)[1].strip()
        try:
            return principal_from_token(token)
        except AuthError as e:
            raise HTTPException(status_code=401, detail=f"invalid token: {e}") from e

    roles = [Role.admin]
    if x_roles:
        roles = []
        for r in x_roles.split(","):
            try:
                roles.append(Role(r.strip()))
            except ValueError:
                continue
        roles = roles or [Role.viewer]
    return Principal(
        subject=x_subject or "local-dev",
        tenant_id=x_tenant_id or "default",
        roles=roles,
    )


def metrics_endpoint() -> Response:
    body, content_type = metrics_response()
    return Response(content=body, media_type=content_type)
