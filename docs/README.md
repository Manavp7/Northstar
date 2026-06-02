# Northstar API & SDK docs

Two engines, one contract. Both expose interactive docs when running:

| Engine | Swagger UI | OpenAPI JSON (live) | Committed spec |
|---|---|---|---|
| Cosmos Factory (#1) | http://localhost:8001/docs | http://localhost:8001/openapi.json | [`api/factory.openapi.json`](api/factory.openapi.json) |
| Nemotron Brain (#2) | http://localhost:8002/docs | http://localhost:8002/openapi.json | [`api/brain.openapi.json`](api/brain.openapi.json) |

Regenerate the committed specs after changing routes:
```bash
python -m sdk.dump_openapi
```

## SDKs (versioned with the platform, 0.1.0)
- Python: [`sdk/python`](../sdk/python/README.md) - `pip install ./sdk/python`
- TypeScript: [`sdk/ts`](../sdk/ts/README.md) - `npm install ./sdk/ts`

Both wrap the same endpoints and carry RBAC headers (`X-Roles`, `X-Tenant-Id`,
`X-Subject`). Codegen clients for other languages can be produced from the
committed OpenAPI specs (e.g. `openapi-generator`).

## Endpoint map

### Factory (Engine #1)
| Method | Path | Purpose |
|---|---|---|
| POST | `/datasets` | register a real, labeled seed set |
| GET | `/datasets`, `/datasets/{id}` | list / fetch (tenant-scoped) |
| POST | `/jobs` | submit a generation job (runs the pipeline) |
| GET | `/jobs`, `/jobs/{id}` | track job status/progress |
| GET | `/eval/{report_id}` | eval report + readiness gate result |
| GET | `/models` | list registered (signed, gated) models |
| POST | `/models/{name}/promote` | promote staging -> production |
| POST | `/feedback` | privacy-safe runtime miss -> generation prompt (seam) |
| GET | `/usage/{tenant_id}` | metering (GPU-hours, samples) |

### Brain (Engine #2)
| Method | Path | Purpose |
|---|---|---|
| POST | `/agent/invoke` | run the agent; returns the full audited trace |
| GET | `/agent/runs`, `/agent/runs/{id}` | inspect runs |
| GET | `/tools` | tool catalog + JSON schemas |
| POST | `/killswitch`, GET `/killswitch/{tenant}` | hard safety stop |
| POST/GET | `/knowledge` | RAG memory add / query |
| GET | `/models/active` | which registry model the Brain serves |
| GET | `/feedback/pending` | queued privacy-safe misses |
