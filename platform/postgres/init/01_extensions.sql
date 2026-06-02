-- Enable pgvector for the Brain's RAG memory store.
CREATE EXTENSION IF NOT EXISTS vector;

-- Per-tenant data isolation is enforced at the application layer via schemas.
-- This bootstrap just guarantees the extension and a shared metadata schema.
CREATE SCHEMA IF NOT EXISTS northstar;
