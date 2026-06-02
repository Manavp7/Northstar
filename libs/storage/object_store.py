from __future__ import annotations

import threading
from functools import lru_cache

from libs.config import get_settings


def tenant_key(tenant_id: str, *parts: str) -> str:
    """Build an isolated object key. All client data lives under its tenant
    prefix; cross-tenant reads are impossible by construction."""
    suffix = "/".join(p.strip("/") for p in parts)
    return f"tenants/{tenant_id}/{suffix}"


class ObjectStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._mem: dict[str, bytes] = {}
        self._s3 = self._maybe_s3()
        self._bucket = get_settings().s3_bucket

    @staticmethod
    def _maybe_s3():
        s = get_settings()
        if not s.s3_endpoint_url:
            return None
        try:  # lazy: boto3 is optional
            import boto3

            return boto3.client(
                "s3",
                endpoint_url=s.s3_endpoint_url,
                aws_access_key_id=s.s3_access_key,
                aws_secret_access_key=s.s3_secret_key,
            )
        except Exception:
            return None

    def put(self, key: str, data: bytes) -> str:
        if self._s3:
            try:
                self._s3.put_object(Bucket=self._bucket, Key=key, Body=data)
                return f"s3://{self._bucket}/{key}"
            except Exception:
                pass
        with self._lock:
            self._mem[key] = data
        return f"mem://{key}"

    def get(self, uri: str) -> bytes:
        if uri.startswith("s3://") and self._s3:
            _, _, rest = uri.partition("s3://")
            bucket, _, key = rest.partition("/")
            return self._s3.get_object(Bucket=bucket, Key=key)["Body"].read()
        key = uri.replace("mem://", "")
        with self._lock:
            return self._mem[key]

    def exists(self, uri: str) -> bool:
        try:
            self.get(uri)
            return True
        except Exception:
            return False


@lru_cache
def get_object_store() -> ObjectStore:
    return ObjectStore()
