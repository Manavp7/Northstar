# Screen -> API Mapping (consolidated)

Every screen and the exact endpoints it consumes. Specs in `docs/api/`;
typed clients in `sdk/`. RBAC headers (`X-Roles`, `X-Tenant-Id`, `X-Subject`)
on every call.

| Screen | Route | Engine | Endpoints (method path) | Min role |
|---|---|---|---|---|
| Jobs | `/factory/jobs` | Factory | `POST /jobs`, `GET /jobs`, `GET /jobs/{id}`, `GET /datasets` | data_engineer |
| Datasets | `/factory/datasets` | Factory | `POST /datasets`, `GET /datasets`, `GET /datasets/{id}` | data_engineer / viewer |
| Eval Report | `/factory/eval/{id}` | Factory | `GET /eval/{report_id}` | viewer |
| Model Registry | `/factory/models` | Factory | `GET /models`, `POST /models/{name}/promote`, `GET /eval/{id}`, `GET /usage/{tenant}` | ml_engineer (promote) |
| Agent Trace | `/brain/runs`, `/brain/runs/{id}` | Brain | `GET /agent/runs`, `GET /agent/runs/{id}`, `POST /agent/invoke` | operator / viewer |
| Live Monitor | `/brain/live` | Brain | `/metrics`, `GET /models/active`, `GET /agent/runs` | viewer |
| Tools & Connectors | `/brain/tools` | Brain | `GET /tools` (+ `allowed_tools` on invoke) | operator |
| Safety | `/brain/safety` | Brain | `GET /killswitch/{tenant}`, `POST /killswitch` | operator |
| Knowledge (RAG) | `/brain/knowledge` | Brain | `POST /knowledge`, `GET /knowledge` | data_engineer / viewer |
| RBAC | `/admin/rbac` | - | server policy (static) | admin |
| Audit Explorer | `/admin/audit` | Brain/Factory | audit read (chain); `GET /agent/runs/{id}` detail | admin / operator |
| Deployments | `/admin/deployments` | infra + Factory | Helm (out-of-band) + `POST /models/{name}/promote`; health from `/metrics` | admin |
| Metering & Billing | `/admin/usage` | Factory | `GET /usage/{tenant_id}` | admin |
| SDK Docs | `/docs` | both | `docs/api/*.openapi.json`, live `/openapi.json`, `/docs` | viewer |
| Demo Sandbox | `/demo` | both | same endpoints, `tenant_id=demo`, `dry_run=true`, mock | viewer |

## Notes
- **Polling vs stream:** Jobs and Runs poll their `GET /{id}` (1-2s) until a
  terminal state; the Live Monitor reads `/metrics` (Grafana embed or scrape).
- **Eval gate is read-only:** the UI never overrides a gate; a failed gate
  simply renders the failing metrics from `gate.reasons`.
- **Seam is mostly server-side:** the Brain emits feedback and drift triggers
  retrains automatically; the UI surfaces it via new model versions (Registry)
  and the "escalated to human / feedback queued" note on Agent Trace. A future
  `GET /feedback/pending` (already on the Brain) can power a "pending feedback"
  admin view.
- **Auth off in mock:** with `AUTH_ENABLED=false` all calls succeed regardless
  of role, but the UI should still send role headers so behavior matches an
  appliance where `AUTH_ENABLED=true`.
