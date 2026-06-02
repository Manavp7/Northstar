"""Secrets provider. Resolves sensitive values (API keys, DB creds, signing
keys) through a pluggable backend selected by ``SECRETS_BACKEND``:

- **env**   (default) : process env / ``.env`` — works on any laptop.
- **file**  : a JSON file at ``SECRETS_FILE`` (e.g. a mounted k8s secret).
- **vault** : HashiCorp Vault KV v2 (``hvac`` imported lazily).

Resolution order for ``env`` and ``file`` always falls back to the environment,
so partial configuration never breaks local dev. The provider is cached.
"""
from __future__ import annotations

import json
import os
import threading
from functools import lru_cache

from libs.config import get_settings


class SecretError(RuntimeError):
    pass


class SecretProvider:
    def __init__(self) -> None:
        s = get_settings()
        self.backend = (s.secrets_backend or "env").lower()
        self._lock = threading.Lock()
        self._cache: dict[str, str] = {}
        self._file_data: dict | None = None
        self._vault: dict | None = None

    # -- backends ---------------------------------------------------------------
    def _from_file(self, key: str) -> str | None:
        if self._file_data is None:
            path = get_settings().secrets_file
            try:
                self._file_data = json.loads(open(path, encoding="utf-8").read()) if path else {}
            except FileNotFoundError:
                raise SecretError(f"SECRETS_FILE not found: {path}") from None
            except json.JSONDecodeError as e:
                raise SecretError(f"SECRETS_FILE is not valid JSON: {e}") from None
        val = self._file_data.get(key)
        return str(val) if val is not None else None

    def _from_vault(self, key: str) -> str | None:  # pragma: no cover - needs Vault
        if self._vault is None:
            s = get_settings()
            try:
                import hvac
            except ImportError as e:
                raise SecretError("vault backend needs 'hvac' installed") from e
            if not s.vault_addr or not s.vault_token:
                raise SecretError("VAULT_ADDR and VAULT_TOKEN are required for the vault backend")
            client = hvac.Client(url=s.vault_addr, token=s.vault_token)
            mount, _, path = s.vault_path.partition("/data/")
            read = client.secrets.kv.v2.read_secret_version(path=path or s.vault_path, mount_point=mount or "secret")
            self._vault = read["data"]["data"]
        val = self._vault.get(key)
        return str(val) if val is not None else None

    # -- public -----------------------------------------------------------------
    def get(self, key: str, default: str | None = None) -> str | None:
        with self._lock:
            if key in self._cache:
                return self._cache[key]
            val: str | None = None
            if self.backend == "file":
                val = self._from_file(key)
            elif self.backend == "vault":
                val = self._from_vault(key)
            # env is the backend default and the universal fallback
            if val is None:
                val = os.environ.get(key)
            if val is None:
                return default
            self._cache[key] = val
            return val

    def require(self, key: str) -> str:
        val = self.get(key)
        if val is None:
            raise SecretError(f"required secret not found: {key} (backend={self.backend})")
        return val


@lru_cache
def get_secret_provider() -> SecretProvider:
    return SecretProvider()


def get_secret(key: str, default: str | None = None) -> str | None:
    return get_secret_provider().get(key, default)
