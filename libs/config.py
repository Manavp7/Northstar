"""Central configuration. One switch — ``NORTHSTAR_MODE`` — flips the whole
platform between deterministic mock backends (runs on any laptop) and real
NVIDIA NIM calls (requires a GPU + endpoints)."""
from __future__ import annotations

from enum import Enum
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Mode(str, Enum):
    mock = "mock"
    real = "real"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    mode: Mode = Field(default=Mode.mock, alias="NORTHSTAR_MODE")

    factory_port: int = Field(default=8001, alias="FACTORY_PORT")
    brain_port: int = Field(default=8002, alias="BRAIN_PORT")

    # NIM endpoints (used only in real mode)
    nim_cosmos_predict_endpoint: str = Field(
        default="http://localhost:9101/v1", alias="NIM_COSMOS_PREDICT_ENDPOINT"
    )
    nim_cosmos_transfer_endpoint: str = Field(
        default="http://localhost:9102/v1", alias="NIM_COSMOS_TRANSFER_ENDPOINT"
    )
    nim_cosmos_reason_endpoint: str = Field(
        default="http://localhost:9103/v1", alias="NIM_COSMOS_REASON_ENDPOINT"
    )
    nim_nemotron_nano_endpoint: str = Field(
        default="http://localhost:9201/v1", alias="NIM_NEMOTRON_NANO_ENDPOINT"
    )
    nim_nemotron_super_endpoint: str = Field(
        default="http://localhost:9202/v1", alias="NIM_NEMOTRON_SUPER_ENDPOINT"
    )
    nim_nemotron_ultra_endpoint: str = Field(
        default="http://localhost:9203/v1", alias="NIM_NEMOTRON_ULTRA_ENDPOINT"
    )
    nvidia_api_key: str = Field(default="", alias="NVIDIA_API_KEY")

    # Infra (optional — in-memory fallbacks if unset/unreachable)
    database_url: str = Field(default="", alias="DATABASE_URL")
    redis_url: str = Field(default="", alias="REDIS_URL")
    s3_endpoint_url: str = Field(default="", alias="S3_ENDPOINT_URL")
    s3_access_key: str = Field(default="", alias="S3_ACCESS_KEY")
    s3_secret_key: str = Field(default="", alias="S3_SECRET_KEY")
    s3_bucket: str = Field(default="northstar", alias="S3_BUCKET")
    mlflow_tracking_uri: str = Field(default="", alias="MLFLOW_TRACKING_URI")

    # Governance / auth
    auth_enabled: bool = Field(default=False, alias="AUTH_ENABLED")
    audit_log_path: str = Field(default=".northstar_data/audit.log", alias="AUDIT_LOG_PATH")
    # OIDC / JWT. In mock dev a local HS256 secret signs short-lived dev tokens;
    # on an appliance set the issuer + JWKS for RS256 verification.
    auth_algorithm: str = Field(default="HS256", alias="AUTH_ALGORITHM")
    auth_jwt_secret: str = Field(default="northstar-dev-secret", alias="AUTH_JWT_SECRET")
    oidc_issuer: str = Field(default="", alias="OIDC_ISSUER")
    oidc_audience: str = Field(default="northstar", alias="OIDC_AUDIENCE")
    oidc_jwks_url: str = Field(default="", alias="OIDC_JWKS_URL")

    # Secrets provider: env (default) | file | vault
    secrets_backend: str = Field(default="env", alias="SECRETS_BACKEND")
    secrets_file: str = Field(default="", alias="SECRETS_FILE")
    vault_addr: str = Field(default="", alias="VAULT_ADDR")
    vault_token: str = Field(default="", alias="VAULT_TOKEN")
    vault_path: str = Field(default="secret/data/northstar", alias="VAULT_PATH")

    # Compute runner: local (default, synchronous) | ray (distributed)
    compute_backend: str = Field(default="local", alias="COMPUTE_BACKEND")
    ray_address: str = Field(default="", alias="RAY_ADDRESS")
    compute_max_workers: int = Field(default=4, alias="COMPUTE_MAX_WORKERS")

    # RAG memory backend: auto (pg if DATABASE_URL else memory) | memory | pgvector
    memory_backend: str = Field(default="auto", alias="MEMORY_BACKEND")

    # Telemetry consent (D3.5). On-prem/sovereign buyers can refuse outbound
    # telemetry; metering still works locally for invoicing, but nothing is
    # exported unless consent is given.
    telemetry_enabled: bool = Field(default=True, alias="TELEMETRY_ENABLED")
    telemetry_default_consent: bool = Field(default=True, alias="TELEMETRY_DEFAULT_CONSENT")

    # Eval
    eval_thresholds_path: str = Field(default="eval/thresholds.yaml", alias="EVAL_THRESHOLDS_PATH")

    @property
    def is_real(self) -> bool:
        return self.mode == Mode.real


@lru_cache
def get_settings() -> Settings:
    return Settings()
