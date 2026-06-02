"""RAG memory. Stores knowledge snippets as embeddings and retrieves the most
relevant for grounding, with per-tenant isolation enforced on every read/write.

Pluggable backend (``MEMORY_BACKEND``):
- **memory** (default) : in-process cosine index — no database, authoritative
  for dev/tests.
- **pgvector** : Postgres + pgvector for durable, shared retrieval across
  replicas (sqlalchemy imported lazily). ``auto`` selects pgvector when
  ``DATABASE_URL`` is set and the driver is importable, else memory.
"""
from __future__ import annotations

import threading
import uuid
from functools import lru_cache
from typing import Any, Protocol

import numpy as np

from libs.config import get_settings
from libs.modeladapters import feature_vector

EMBED_DIM = 3


def embed(text: str, dim: int = EMBED_DIM) -> list[float]:
    """Deterministic text embedding stand-in. In real mode this would call the
    Nano Omni / embedding NIM; the index math is identical."""
    return feature_vector("embed", text, dim=dim)


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(a @ b / (na * nb))


class MemoryBackend(Protocol):
    def add(self, tenant_id: str, kid: str, text: str, vec: list[float], metadata: dict) -> None: ...
    def query(self, tenant_id: str, qvec: list[float], k: int) -> list[dict]: ...


class InMemoryBackend:
    name = "memory"

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._mem: dict[str, list[tuple[str, str, list[float], dict]]] = {}

    def add(self, tenant_id: str, kid: str, text: str, vec: list[float], metadata: dict) -> None:
        with self._lock:
            self._mem.setdefault(tenant_id, []).append((kid, text, vec, metadata))

    def query(self, tenant_id: str, qvec: list[float], k: int) -> list[dict]:
        q = np.asarray(qvec)
        items = self._mem.get(tenant_id, [])
        scored: list[dict[str, Any]] = [
            {"id": i, "text": t, "metadata": m, "score": round(_cosine(q, np.asarray(v)), 4)}
            for (i, t, v, m) in items
        ]
        scored.sort(key=lambda d: d["score"], reverse=True)
        return scored[:k]


class PgVectorBackend:  # pragma: no cover - requires Postgres + pgvector
    """Durable retrieval on Postgres + pgvector. Activated only when a database
    is configured and reachable; falls back to in-memory otherwise."""

    name = "pgvector"

    def __init__(self, url: str) -> None:
        from sqlalchemy import create_engine
        from sqlalchemy import text as sql

        self._sql = sql
        self.engine = create_engine(url, pool_pre_ping=True)
        with self.engine.begin() as cx:
            cx.execute(sql("CREATE EXTENSION IF NOT EXISTS vector"))
            cx.execute(sql("CREATE SCHEMA IF NOT EXISTS northstar"))
            cx.execute(
                sql(
                    f"""CREATE TABLE IF NOT EXISTS northstar.rag_memory (
                        id text PRIMARY KEY,
                        tenant_id text NOT NULL,
                        text text NOT NULL,
                        embedding vector({EMBED_DIM}) NOT NULL,
                        metadata jsonb DEFAULT '{{}}'::jsonb
                    )"""
                )
            )
            cx.execute(
                sql(
                    "CREATE INDEX IF NOT EXISTS rag_memory_tenant_idx "
                    "ON northstar.rag_memory (tenant_id)"
                )
            )

    def add(self, tenant_id: str, kid: str, text: str, vec: list[float], metadata: dict) -> None:
        import json

        with self.engine.begin() as cx:
            cx.execute(
                self._sql(
                    "INSERT INTO northstar.rag_memory (id, tenant_id, text, embedding, metadata) "
                    "VALUES (:id, :tid, :text, :emb, CAST(:meta AS jsonb)) ON CONFLICT (id) DO NOTHING"
                ),
                {"id": kid, "tid": tenant_id, "text": text, "emb": str(vec), "meta": json.dumps(metadata)},
            )

    def query(self, tenant_id: str, qvec: list[float], k: int) -> list[dict]:
        with self.engine.begin() as cx:
            rows = cx.execute(
                self._sql(
                    "SELECT id, text, metadata, 1 - (embedding <=> :q) AS score "
                    "FROM northstar.rag_memory WHERE tenant_id = :tid "
                    "ORDER BY embedding <=> :q LIMIT :k"
                ),
                {"q": str(qvec), "tid": tenant_id, "k": k},
            ).mappings().all()
        return [
            {"id": r["id"], "text": r["text"], "metadata": r["metadata"], "score": round(float(r["score"]), 4)}
            for r in rows
        ]


def _select_backend() -> MemoryBackend:
    s = get_settings()
    choice = (s.memory_backend or "auto").lower()
    want_pg = choice == "pgvector" or (choice == "auto" and bool(s.database_url))
    if want_pg and s.database_url:
        try:  # pragma: no cover - depends on a live database
            return PgVectorBackend(s.database_url)
        except Exception:
            pass  # in-memory stays authoritative if the DB is unavailable
    return InMemoryBackend()


class MemoryStore:
    def __init__(self) -> None:
        self.backend = _select_backend()

    def add(self, tenant_id: str, text: str, metadata: dict | None = None) -> str:
        kid = uuid.uuid4().hex[:12]
        self.backend.add(tenant_id, kid, text, embed(text), metadata or {})
        return kid

    def query(self, tenant_id: str, text: str, k: int = 3) -> list[dict]:
        return self.backend.query(tenant_id, embed(text), k)


@lru_cache
def get_memory() -> MemoryStore:
    return MemoryStore()
