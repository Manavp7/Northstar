# ABC Physical-AI Platform (Northstar)

Two reusable engines on open NVIDIA models, connected by a closed
train -> deploy -> feedback loop:

- **Engine #1 - Cosmos Factory** (`factory/`): turns a tiny real dataset into
  unlimited synthetic + edge-case data and a validated, signed model.
- **Engine #2 - Nemotron Brain** (`brain/`): an on-prem agent runtime that
  perceives, reasons, plans, and acts - with RBAC + immutable audit + a kill-switch.
- **Engine #3 - Distillation Factory** (`distill/`): compresses a gated teacher
  model into a smaller, retention-gated edge "student" for on-device inference.
- **The Seam** (`seam/`): runtime misses from the Brain drive drift detection and
  targeted retraining back in the Factory - the loop closes itself.
- **Shared spine** (`libs/`): config, schemas, RBAC + audit + JWT auth, secrets,
  compute runner, model registry, model adapters, eval harness, telemetry/metering/consent.
- **Console** (`frontend/`): a dark, dense operator UI over all engines.

The whole platform runs on any laptop in **mock mode** and flips to live
NVIDIA NIMs with a single env switch when you rent a GPU.

## Quickstart (no GPU)

```bash
make install           # create venv + install (editable)
cp .env.example .env    # NORTHSTAR_MODE=mock by default
make factory            # Engine #1 on :8001  (separate terminal)
make brain              # Engine #2 on :8002  (separate terminal)
make golden-path        # run weld-QC end-to-end against mock backends
make demo               # run the full closed loop (factory -> brain -> feedback)
make distill            # Engine #3: distill the teacher into edge students
make redteam            # safety invariants incl. RAG document-injection
make eval-gate          # multi-vertical readiness gate (weld / casting / surface)
make frontend-test      # frontend unit tests (vitest)
```

Open API docs at `http://localhost:8001/docs` and `http://localhost:8002/docs`.

## Console (frontend)

```bash
make frontend-install   # npm install (frontend/)
make frontend-dev       # Vite dev server on :3000
make frontend-build     # production build
```

The console auto-detects live engines: if `:8001`/`:8002` answer `/healthz`
it flips from mock to **real** mode and reads/writes the live APIs. Otherwise it
runs entirely on deterministic client-side mocks. Pages:

- **Factory** - Data Connectors, Pipeline Jobs, Datasets, Model Registry
- **Brain** - Agent Traces, Live Monitor, Tool Registry, RAG Memory
- **Distill Factory** - Distillation / Edge (teacher -> student)
- **Closed Loop** - Drift & Retraining Queue
- **Governance** - Audit Ledger, Compliance Center, Usage Billing, ROI Calculator
- **Playground** - guided Weld-QC demo

See `runbooks/frontend.md`.

## What's in the platform

| Capability | Where | Notes |
|---|---|---|
| Synthetic gen + auto-label + critique | `factory/` | Cosmos Predict/Transfer/Reason adapters |
| Eval-as-gate (per vertical) | `eval/`, `libs/eval/` | weld-qc, casting-qc, surface-inspection |
| Model registry + cards + signing + SBOM | `libs/registry/`, `security/` | refused registration if the gate fails |
| Agent runtime (perceive/reason/plan/act) | `brain/` | Nemotron Nano/Super/Ultra adapters |
| **Perception cache** | `brain/perception.py` | content-addressed LRU, cuts repeat GPU calls |
| RAG grounding memory | `brain/memory.py` | in-memory; pgvector when `DATABASE_URL` set |
| Guardrails + PII scrub + kill-switch | `security/`, `brain/` | injection blocks actuation, routes to human |
| Red-team harness (+ **RAG injection**) | `security/redteam.py` | `make redteam`, also a CI job |
| **Data connectors** | `ingest/` | RTSP/GenICam, OPC-UA/Modbus, DICOM, S3/SFTP |
| **Annotation + IAA scoring** | `factory/annotation.py` | CVAT/Label Studio, Fleiss' kappa |
| **Model distillation (teacher->student)** | `distill/` | Engine #3, retention-gated edge models, `make distill` |
| Drift detection -> targeted retrain | `seam/` | the closed loop |
| RBAC + hash-chained audit | `libs/rbac_audit/` | tamper-evident ledger |
| **JWT auth (OIDC/RS256 + dev HS256)** | `libs/auth/` | enforced when `AUTH_ENABLED=true` |
| **Secrets provider (env/file/Vault)** | `libs/secrets/` | credentials never read from env directly |
| **Compute runner (local/Ray)** | `libs/compute/` | fans Factory work across workers |
| Metering + **telemetry consent** | `libs/telemetry/` | local billing; export gated by consent |

### Data connectors (`ingest/`)

First-class adapters that pull real-world signals into the Factory. Each has a
deterministic **mock** pump (runs on a laptop; never imports the source library)
and a lazily-imported **real** backend:

- Frame sources: `rtsp`, `genicam` (cameras), `dicom` (PACS), `s3`, `sftp` (batch)
  -> curate straight into seed datasets via `POST /connectors/{id}/ingest`.
- Signal sources: `opcua`, `modbus` (PLC/SCADA) -> line state for the Brain.

### Telemetry consent (`libs/telemetry/consent.py`)

On-prem / sovereign buyers can refuse outbound telemetry. Local metering for
invoicing is unaffected; nothing leaves the appliance unless `TELEMETRY_ENABLED`
and the tenant has consented. Manage via `GET/POST /telemetry/consent`.

### Distillation Factory (`distill/`, Engine #3)

Turns a gated teacher into an edge student across size profiles
(`edge-nano` / `edge-small` / `edge-balanced`). The student only registers if it
clears the **retention gate** (keeps >= `min_retention` of the teacher's recall).
Drive it via `GET /distill/profiles`, `POST /distill`, `GET /students`, or run
`make distill`. The Brain then serves a student on the edge with
`GET /models/active?profile=edge-nano` (falling back to the full model when no
student exists for that profile).

### Auth & secrets (`libs/auth/`, `libs/secrets/`)

With `AUTH_ENABLED=true`, every privileged route requires a verified
`Authorization: Bearer <jwt>`. Local/dev tokens are HS256-signed
(`POST /auth/dev-token`); a real appliance verifies RS256 tokens against an OIDC
issuer's JWKS. Secrets resolve through a pluggable provider (env / file / Vault),
so credentials are never read from the environment directly.

## With dev infra

```bash
make install-infra      # pg+pgvector, redis, s3, mlflow clients
make infra-up           # docker compose: Postgres, MinIO, Redis, MLflow, Grafana
```

## On a rented GPU (real models)

1. Deploy the NVIDIA NIMs (Cosmos Predict/Transfer/Reason, Nemotron Nano/Super/Ultra).
2. Set `NORTHSTAR_MODE=real` and the `NIM_*_ENDPOINT` + `NVIDIA_API_KEY` vars in `.env`.
3. `make gpu-smoke` validates one real NIM end-to-end, then everything else works unchanged.

See `runbooks/gpu-smoke-test.md`.

## Layout

| Path | What |
|---|---|
| `libs/` | shared spine (config, schemas, rbac_audit, auth, secrets, compute, registry, modeladapters, eval, telemetry) |
| `factory/` | Engine #1 - curation, generation, reason/label, annotation, post-train, eval, API |
| `brain/` | Engine #2 - router, perception (+cache), reasoning, tools, memory/RAG (pgvector), orchestration, API |
| `distill/` | Engine #3 - teacher->student distillation, retention-gated edge models |
| `ingest/` | data connectors (camera, PLC, DICOM, batch) with mock + real backends |
| `seam/` | drift detection + the closed-loop feedback publisher |
| `security/` | guardrails, model supply-chain (sign + SBOM), red-team harness |
| `eval/` | held-out sets, per-vertical readiness thresholds, eval-as-gate |
| `frontend/` | React + Vite + TS + Tailwind operator console (mock/real) |
| `sdk/` | TypeScript + Python client SDKs |
| `runbooks/` | golden-path, gpu-smoke, frontend, DR, airgap-update |
| `platform/` | docker-compose, Helm chart, airgap installer, observability |

Build context: [BuildPlan_Extended.md](BuildPlan_Extended.md) and
[ABC_PhysicalAI_ExecutionPlan.md](ABC_PhysicalAI_ExecutionPlan.md).
