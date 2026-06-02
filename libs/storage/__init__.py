"""Object storage + per-tenant namespacing. Uses MinIO/S3 when configured,
otherwise an in-memory store so dev needs no infra. Tenant isolation is
enforced by prefixing every key with the tenant id."""
from libs.storage.object_store import ObjectStore, get_object_store, tenant_key

__all__ = ["ObjectStore", "get_object_store", "tenant_key"]
