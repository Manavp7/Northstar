"""JWT authentication.

Two verification paths, chosen by config (mirrors the platform's mock/real split):

- **HS256 (dev)** : a local shared secret signs short-lived tokens. Implemented
  here with the stdlib (hmac/hashlib/base64) so local dev + tests need no extra
  dependency. Use ``issue_dev_token`` to mint one.
- **RS256 (real)** : tokens from a real OIDC issuer are verified against its
  JWKS. ``PyJWT`` + ``httpx`` are imported lazily; configure ``OIDC_ISSUER`` /
  ``OIDC_JWKS_URL`` / ``OIDC_AUDIENCE``.

``principal_from_token`` maps verified claims onto an RBAC ``Principal``.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

from libs.config import get_settings
from libs.rbac_audit import Principal, Role


class AuthError(RuntimeError):
    pass


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(seg: str) -> bytes:
    pad = "=" * (-len(seg) % 4)
    return base64.urlsafe_b64decode(seg + pad)


# ---- HS256 (local/dev) ---------------------------------------------------------
def issue_dev_token(
    subject: str,
    tenant_id: str,
    roles: list[str] | None = None,
    ttl_seconds: int = 3600,
) -> str:
    """Mint a short-lived HS256 token for local dev / demos. Never use the dev
    secret on an appliance — set a real OIDC issuer instead."""
    s = get_settings()
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": subject,
        "tid": tenant_id,
        "roles": roles or ["admin"],
        "aud": s.oidc_audience,
        "iss": "northstar-dev",
        "iat": now,
        "exp": now + ttl_seconds,
    }
    signing_input = f"{_b64url_encode(json.dumps(header).encode())}.{_b64url_encode(json.dumps(payload).encode())}"
    sig = hmac.new(s.auth_jwt_secret.encode(), signing_input.encode(), hashlib.sha256).digest()
    return f"{signing_input}.{_b64url_encode(sig)}"


def _verify_hs256(token: str) -> dict:
    s = get_settings()
    try:
        header_b64, payload_b64, sig_b64 = token.split(".")
    except ValueError:
        raise AuthError("malformed token") from None
    signing_input = f"{header_b64}.{payload_b64}"
    expected = hmac.new(s.auth_jwt_secret.encode(), signing_input.encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(expected, _b64url_decode(sig_b64)):
        raise AuthError("bad signature")
    claims = json.loads(_b64url_decode(payload_b64))
    if claims.get("exp", 0) < int(time.time()):
        raise AuthError("token expired")
    if claims.get("aud") not in (None, s.oidc_audience):
        raise AuthError("audience mismatch")
    return claims


# ---- RS256 (real OIDC) ---------------------------------------------------------
def _verify_rs256(token: str) -> dict:  # pragma: no cover - needs an IdP
    s = get_settings()
    try:
        import jwt
        from jwt import PyJWKClient
    except ImportError as e:
        raise AuthError("real OIDC verification needs 'pyjwt[crypto]' installed") from e
    jwks_url = s.oidc_jwks_url or (s.oidc_issuer.rstrip("/") + "/.well-known/jwks.json")
    signing_key = PyJWKClient(jwks_url).get_signing_key_from_jwt(token).key
    return jwt.decode(
        token,
        signing_key,
        algorithms=["RS256"],
        audience=s.oidc_audience,
        issuer=s.oidc_issuer or None,
    )


def verify_token(token: str) -> dict:
    s = get_settings()
    # Real RS256 verification kicks in only when an issuer/JWKS is configured.
    if s.oidc_issuer or s.oidc_jwks_url:
        return _verify_rs256(token)
    return _verify_hs256(token)


def principal_from_token(token: str) -> Principal:
    claims = verify_token(token)
    roles: list[Role] = []
    for r in claims.get("roles", []) or []:
        try:
            roles.append(Role(r))
        except ValueError:
            continue
    return Principal(
        subject=claims.get("sub", "unknown"),
        tenant_id=claims.get("tid") or claims.get("tenant_id") or "default",
        roles=roles or [Role.viewer],
    )
