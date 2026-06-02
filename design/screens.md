# Screens - IA, Flows, States, and API Mapping

Every screen lists: route, purpose, information architecture / layout, component
inventory, primary flow(s), states (empty / loading / error / realtime), a
low-fi wireframe sketch, and the exact backend endpoints it consumes (see
`docs/api/`).

Three top-level surfaces in the sidebar: **Factory** (Engine #1), **Brain**
(Engine #2), **Governance**. Plus **SDK Docs** and a **Demo Sandbox**.

Global: tenant switcher + `mock`/`real` mode badge in the CommandBar; the
KillSwitchIndicator is pinned on all Brain screens.

---

## A. Factory Console (Engine #1)

### A1. Jobs - `/factory/jobs`
**Purpose:** create and monitor synthetic-data generation runs.

**IA / layout:** PageHeader ("Generation Jobs", primary action "New job") +
filter row (status, vertical, date) + DataTable. Right-side drawer for job
detail with live progress.

**Components:** DataTable (id, status badge, progress bar, produced/rejected
mono, quality, created), StatTile row (running / succeeded today / samples
produced / reject rate), NewJobDialog (seed dataset select, n_samples, quality
2b/14b, transfer variations multiselect, edge-case prompts, seed),
AgentTraceless ProgressStepper (generate -> reason/label -> train -> eval-gate).

**Primary flow - create a generation job:**
1. Click "New job" -> dialog. 2. Pick seed dataset, set params. 3. Submit ->
row appears `queued`, drawer opens. 4. Progress streams 0->1 across pipeline
stages. 5. On success: links to the augmented dataset, eval report, and (if the
gate passed) the new model version. On gate fail: red banner with the failing
metric(s) and a "view eval" link.

**States:** empty ("No jobs yet - create one from a seed dataset"); loading
(shimmer rows); per-job running (animated progress, ETA); error (failed job row
with `error` + retry); realtime (poll `GET /jobs/{id}` ~1s or SSE).

**Wireframe:**
```
+--------------------------------------------------------------+
| Generation Jobs                              [ + New job ]   |
| [status v][vertical v][date v]                  search...    |
+-----+-------------+----------+----------+---------+----------+
| id  | status      | progress | produced | reject% | created  |
| a1f | RUNNING ███ |  70%     |  266     |  26%    | 2m ago   |  -> drawer
| 9c2 | SUCCEEDED   | 100%     |  473     |  21%    | 1h ago   |
+-----+-------------+----------+----------+---------+----------+
```

**API:** `POST /jobs`, `GET /jobs?tenant_id=`, `GET /jobs/{id}`,
`GET /datasets?tenant_id=` (seed picker).

### A2. Datasets - `/factory/datasets`
**Purpose:** versioned datasets with provenance and diffs.

**IA:** DataTable (name, kind real/synthetic/mixed, version, n_real/n_synthetic,
rejected, vertical, created). Detail view: stats, DonutBalance (class balance +
rejected share), sample grid with ProvenanceTag per sample, DiffView vs parent.

**Primary flows:** (a) register a seed set (upload/URI list + labels) ->
`POST /datasets`; (b) open an augmented dataset, inspect provenance (generator +
seed per sample), diff against the seed it derived from.

**States:** empty ("Register your first real, labeled seed set"); loading;
error; large datasets -> virtualized sample grid; mixed dataset shows
real/synthetic split prominently.

**Wireframe:**
```
+-----------------------------+   Dataset: weld-seed-augmented v2 (mixed)
| name        kind   v  n     |   real 15  synthetic 473  rejected 127
| weld-seed   real   1  15    |   [donut: balance]   [DiffView vs v1]
| ..-augmented mixed 2  488   |   samples:  [img] synthetic cosmos-predict seed=42
+-----------------------------+            [img] real human-capture
```

**API:** `POST /datasets`, `GET /datasets?tenant_id=`, `GET /datasets/{id}?tenant_id=`.

### A3. Eval Reports - `/factory/eval/{reportId}`
**Purpose:** prove a model is production-ready (the gate).

**IA:** Header with overall **ReadinessGate** badge (PASS/FAIL). Grid of
GaugeThreshold cards: recall vs min, false-reject vs max, synthetic uplift vs
min, FID vs max. BarCompare: real-only vs augmented accuracy. KeyValueList
(model ref, dataset, thresholds, timestamps).

**Primary flow:** open from a job/model; read pass/fail; if fail, each failing
gauge is red with the reason text mirrored from `gate.reasons`.

**States:** loading; not-found; PASS (green header) / FAIL (red header + reasons
list). No "edit" - reports are immutable.

**Wireframe:**
```
Eval Report  weld-qc-detector:1            [ READINESS: PASS ]
[recall 0.999 >=0.995 OK] [FRR 0.003 <=0.02 OK]
[uplift +0.17 >=0.0 OK ] [FID 0.01 <=50 OK]
[ bars: real-only 0.80  |  augmented 0.91 ]
```

**API:** `GET /eval/{report_id}`.

### A4. Model Registry - `/factory/models`
**Purpose:** versions, model cards, promotion.

**IA:** DataTable (ref, stage badge none/staging/production/archived,
readiness, nim_uri mono, signed?, created). Detail drawer: **model card**
(intended use, training data, eval summary, synthetic:real ratio, licenses),
supply-chain (signature + SBOM link), eval report link, Promote control.

**Primary flow - promote a model:**
1. Open a `staging` version that passed the gate. 2. Review card + eval. 3.
"Promote to production" -> ConfirmDialog (states it will be served by the
Brain). 4. Prior production auto-archived; badge flips. Roll back by re-promoting
a previous version.

**States:** empty ("No models yet - run a generation job"); a model that failed
the gate never appears here (registration is refused); signature-invalid ->
danger chip.

**Wireframe:**
```
Models                                          tenant: acme-weld
ref                     stage        readiness  signed  nim_uri
weld-qc-detector:2      PRODUCTION   PASS       yes     nim://...:..  -> card
weld-qc-detector:1      ARCHIVED     PASS       yes     nim://...:..
```

**API:** `GET /models?tenant_id=`, `POST /models/{name}/promote`,
`GET /eval/{report_id}` (linked), `GET /usage/{tenant_id}` (header stat).

---

## B. Brain Ops Console (Engine #2)

> KillSwitchIndicator + DryRun banner present on all B screens.

### B1. Agent Trace - `/brain/runs` and `/brain/runs/{runId}`
**Purpose:** see exactly what the agent perceived, reasoned, and did - with
per-step audit drill-down. This is the trust surface.

**IA:** List of runs (DataTable: run id, objective, outcome
success/needs_human/fail, #steps, model(s) used, time). Detail =
**AgentTraceTimeline** (perceive -> reason -> plan -> tool -> act). Each node
expands to StepDetailDrawer with payload + linked audit event hash.

**Primary flow - review a run:**
1. Open run. 2. Read timeline top-to-bottom. 3. Expand the `reason` node to see
which model the router chose and why; expand `act` nodes to see tool args,
result, and whether it was `simulated`/`blocked`. 4. If `needs_human`, an
"Escalated to human" banner explains the low-confidence reason and links the
feedback that was sent to the Factory.

**States:** empty; loading; run in progress (streaming steps); needs_human
(amber banner); blocked (kill-switch banner on act nodes); error.

**Wireframe:**
```
Run  bfc308  "inspect weld for defects"     outcome: NEEDS_HUMAN
o perceive   nano-omni    12ms   conf 0.55  1 detection
o reason     ultra-3      40ms   "minimal safe action..."
o plan       ultra-3            planned 2 actions; needs_human=true
o act        flag_defect  [SIMULATED]  severity=high
o act        notify_operator     delivered
[i] escalated to human; feedback queued -> Factory
```

**API:** `GET /agent/runs?tenant_id=`, `GET /agent/runs/{run_id}`,
`POST /agent/invoke` (manual run), audit via Governance `D2`.

### B2. Live Inference Monitor - `/brain/live`
**Purpose:** real-time health of the runtime.

**IA:** StatTile row (runs/min, p95 latency, needs_human rate, block rate).
TimeSeries (latency by model), router decision mix (Nano/Super/Ultra share),
active model chip (from registry). Recent runs ticker.

**Primary flow:** glance health; spot a latency or needs_human spike; click a
spike to filter B1 runs in that window.

**States:** loading; no traffic ("Idle - no runs in the last 15m"); degraded
(p95 over SLO -> warn); realtime (metrics poll/stream from `/metrics`).

**API:** `/metrics` (Prometheus, via Grafana embed or direct scrape),
`GET /models/active?tenant_id=`, `GET /agent/runs?tenant_id=`.

### B3. Tools & Connectors - `/brain/tools`
**Purpose:** view/configure the tool catalog the agent may call.

**IA:** Grid of ToolCard (halt_line, flag_defect, notify_operator, cosmos_reason,
query_knowledge). Each shows description, **actuating** flag, and a JSON-schema
viewer for its parameters. Per-tenant enable/disable (allowed_tools).

**Primary flow:** disable a tool for a tenant; confirm actuating tools require
the `operator` role + act permission to ever execute (shown inline).

**States:** loading; schema invalid (shouldn't happen - shows raw); read-only
for non-admins.

**API:** `GET /tools`. (Per-tenant tool policy is sent as `allowed_tools` on
`POST /agent/invoke`.)

### B4. Safety - Kill-switch & Dry-run - `/brain/safety`
**Purpose:** the hard stop and the simulate mode.

**IA:** Large **KillSwitchControl** (Armed / ENGAGED) with current status and
who last changed it (from audit). DryRunToggle with explanation. Recent
safety-related audit events.

**Primary flow - engage kill-switch:**
1. Click Engage -> ConfirmDialog ("Blocks ALL actuation for tenant acme-weld").
2. Confirm -> status flips to ENGAGED (danger), pinned indicator turns red
everywhere. 3. Agents keep perceiving/reasoning but every actuating tool returns
`blocked`. 4. Release with confirm.

**States:** Armed (normal), ENGAGED (danger, prominent), transitioning.

**API:** `GET /killswitch/{tenant_id}`, `POST /killswitch`.

### B5. Knowledge (RAG) - `/brain/knowledge`
**Purpose:** manage grounding knowledge the agent retrieves.

**IA:** DataTable of snippets (text, metadata, added). Add form. Query tester
(enter a query -> ranked results with cosine score).

**Primary flow:** add an SOP snippet; test that a relevant objective retrieves
it (score shown).

**States:** empty ("No knowledge yet"); loading; query with no hits.

**API:** `POST /knowledge`, `GET /knowledge?tenant_id=&q=&k=`.

---

## C. Governance / Admin

### C1. RBAC - `/admin/rbac`
View the role -> permission policy (RBACMatrix) and the current principals.
Read-only reflection of the server policy (viewer / data_engineer / ml_engineer
/ operator / admin). **API:** static policy + (future) user directory.

### C2. Audit Explorer - `/admin/audit`
**Purpose:** the immutable, hash-chained record of everything.

**IA:** AuditExplorer (virtualized): seq, time, actor, action, resource, hash
(mono). Chain-integrity banner (valid/broken). Filters: tenant, action, range.
Click an event -> linked resource (run/model/dataset).

**States:** loading; integrity VALID (subtle) / BROKEN (danger, blocks trust);
empty per filter.

**API:** audit read (exposed via Brain `GET /agent/runs` detail today;
production adds a dedicated `/audit` read endpoint backed by the same chain).

### C3. Deployments - `/admin/deployments`
**Purpose:** canary + rollback for the Brain / models.

**IA:** CanaryControl (stable vs canary weight, candidate tag, health deltas),
Promote / Roll back buttons (ConfirmDialog). History of releases. Mirrors
`runbooks/canary-rollback.md`.

**Primary flow:** raise canary weight -> watch deltas -> promote or roll back.
Model-only rollback re-promotes a prior registry version.

**API:** infra/Helm (out of band) + `POST /models/{name}/promote` for
model-level rollback; health from `/metrics`.

### C4. Metering & Billing - `/admin/usage`
**Purpose:** usage by the three sellable units.

**IA:** UsageMeter per tenant (GPU-hours, agent-runs, seats, samples), period
selector, trend, export CSV. Plan/limits panel.

**States:** loading; empty (new tenant); over-limit (warn).

**API:** `GET /usage/{tenant_id}`.

---

## D. SDK Docs Portal - `/docs`
Embeds Swagger UI for both engines (`/docs` on each) + the committed specs in
`docs/api/`. Tabs: Python SDK, TypeScript SDK (quickstarts), endpoint map,
auth/RBAC headers. CodeBlock snippets copyable. **API:** serves
`docs/api/*.openapi.json`; live `/openapi.json` when engines run.

## E. Prospect Demo Sandbox - `/demo`
A sanitized, guided Vision-QC demo for sales: a fixed seed dataset, a "Generate"
button (mock), an eval gate that visibly passes, and a Brain run on sample
frames showing perceive->reason->act with a forced ambiguous frame to showcase
human-in-the-loop. No real client data; tenant pinned to `demo`; actuation
forced to dry-run.

**Flow:** Generate -> watch gate pass -> Promote -> run agent on 3 frames (one
clear defect, one nominal, one ambiguous) -> see the closed loop explanation.

**API:** same endpoints, `tenant_id=demo`, `dry_run=true`, `mock` mode.

---

## Cross-cutting interaction patterns
- **Realtime:** TanStack Query polling (1-2s) for jobs/runs; Grafana embed or
  SSE for `/metrics`. Never auto-scroll a list being read; show a "N new" pill.
- **Optimistic + reconciled:** promote/killswitch update UI immediately, then
  reconcile with the server response; revert + toast on failure.
- **Drill-down everywhere:** job -> dataset -> eval -> model -> audit are all
  cross-linked; the agent trace links to the exact audit hashes.
- **Provenance + safety are never hidden:** synthetic/real, gate result, and
  killswitch/dry-run state are always visible in context.
