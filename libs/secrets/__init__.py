"""Pluggable secrets provider (env | file | vault). Sensitive values resolve
through ``get_secret`` so the rest of the platform never reads os.environ
directly for credentials."""
from libs.secrets.provider import (
    SecretError,
    SecretProvider,
    get_secret,
    get_secret_provider,
)

__all__ = ["SecretError", "SecretProvider", "get_secret", "get_secret_provider"]
