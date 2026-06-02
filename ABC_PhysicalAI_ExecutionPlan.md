# ABC Physical-AI Platform — Execution Build Plan (How-To, Start to Finish)

> **Reference execution plan (portfolio sample, fictional company "ABC").** This is the *operational* companion to `BuildPlan_Extended.md`.
> That doc says **what** to build and **why**. This doc says **how** to build it, **in what order**, **who owns each step**, **what "done" means**, and **where every "extra" (Part D) item is executed** so nothing falls through.
>
> Scope: from Day ?14 (mobilization) to Day 180 (live pilot + v1 GA plan), then the path beyond.

---

## 0. How to use this plan

- The build is **six phases over ~26 weeks**, two delivery pods (Factory, Brain) on one shared platform, plus **four cross-cutting tracks** (Data, MLOps/Platform, Security/Compliance, Commercial) that run the entire time.
- Every task has an **owner role**, **dependencies**, and a **Definition of Done (DoD)**. A phase cannot close until its **exit gate** passes.
- Part D "extras" are not a backlog parked for later — each is **scheduled into the phase where it must exist**. They're tagged inline like `[D2.3]`.
- Pair this with the two Notion databases (Roadmap + Backlog) and the canvas dashboard: this doc is the narrative; those are the trackers.

### Owner role legend

| Code | Role |
|---|---|
| TL | Tech lead / architect |
| PM | Product manager |
| FAC | Factory pod (world-model / CV engineers) |
| DE | Data engineer |
| BRN | Brain pod (LLM / agent engineers) |
| PER | Perception engineer (Nano Omni) |
| MLO | MLOps / platform |
| FS | Full-stack (consoles / SDK) |
| SEC | DevSecOps / compliance |
| SE | Solutions / sales engineer |

---

## 1. Operating model (set this up before any code)

**Pods.** Factory and Brain ship in parallel; the shared platform/MLOps team unblocks both. One backlog per pod + one shared platform backlog.

**Cadence.**
- Daily: per-pod standup (15 min).
- Weekly: cross-pod demo (Fri) — *every* team shows something running. `[D6.3]`
- Every 4 weeks: **gate review** — go/no-go against the phase exit gate; update the living risk register + KPI dashboard. `[D6.2]`

**Definition of Done (global).** Code merged behind tests; runs in the dev cluster via CI; observable (metrics + traces); documented in the repo; for models, **passes eval-as-gate in CI** `[D2.6]`.

**Decision discipline.** Hard rule: **ONE vertical** (weld / casting / surface-defect QC) until both engines pass their gates. New ideas go to the backlog, not the sprint.

**Tooling baseline (decide in week 0, don't relitigate later).**
- Source: monorepo (see §9), trunk-based, PRs required, CODEOWNERS per pod.
- CI/CD: GitHub Actions (or GitLab) ? Argo CD for k8s delivery.
- Project tracking: the two Notion databases already created.
- Secrets: Vault (or sealed-secrets) from day one — never plaintext.

---

## 2. Phase ?2 ? 0 — Mobilization / Pre-flight (Days ?14 to 0)

Goal: when engineers start, the cluster, accounts, data, and legal clearances already exist. **Do not start the 26-week clock until this gate passes.**

### 2.1 People
- [ ] Name the **TL/architect and PM** before everything else (they own this phase). — *PM/TL*
- [ ] Confirm the 12–13 FTE roster; pull RBAC/audit/data engineers from existing ABC Nexus/ABC Analytics staff. — *PM*
- [ ] Schedule a **2-week NVIDIA-stack enablement** (NIM, NeMo, Cosmos, Nemotron blueprints) for the team's first fortnight. *(Risk: talent ramp.)* — *TL*

### 2.2 Legal / licensing — do this FIRST, it gates the business model
- [ ] **License review** `[D1.5]`: written legal sign-off that Cosmos (OpenMDW 1.1) and Nemotron (Open Model License) permit **resale + on-prem redistribution + fine-tuned derivatives**. — *SEC + Legal*
- [ ] Draft the **design-partner agreement template** (data rights, reference clause, success criteria, IP ownership of derivatives). `[D5.3]` — *PM/Legal*
- [ ] Open the **IP question**: are the Causal/Graph methods worth filing? Decide file-vs-trade-secret. `[D5.8]` — *TL/Legal*

### 2.3 Accounts & access
- [ ] NVIDIA: `build.nvidia.com` + Hugging Face access; apply for **NVIDIA Inception / AI Enterprise** relationship (support + blueprints + channel). `[D5.7]` — *TL*
- [ ] Cloud GPU account (CoreWeave / Lambda / AWS p5) provisioned with budget alerts. — *MLO*
- [ ] Container registry, artifact store, and DNS for internal services. — *MLO*

### 2.4 Hardware procurement (long lead — start now)
- [ ] Order **1–2 on-prem reference appliances** (RTX PRO 6000 Blackwell, 96GB). `[D1.6]` — *MLO*
- [ ] **Hedge Blackwell lead times**: confirm a fallback BOM on H100/H200/L40S so the roadmap can't slip on supply. `[D1.6]` — *MLO*
- [ ] Draft the **power/cooling spec sheet** per appliance tier (S/M/hybrid) for client sites. `[D6.6]` — *MLO*

### 2.5 Data — unblock now so nobody waits on a client
- [ ] Acquire **public bootstrap datasets** (industrial defect sets for QC; RSNA/MIDRC etc. for later verticals). — *DE*
- [ ] Stand up the **annotation stack** (CVAT or Label Studio) + a written **labeling SOP** + inter-annotator agreement (IAA) process. `[D1.2]` — *DE*
- [ ] Write the **"production-ready" definition** for the chosen vertical with hard numbers (e.g. QC recall ? 99.5% @ ? 2% false-reject, with confidence intervals on a held-out real set). `[D1.3]` — *PM/TL*

**Exit gate (Phase ?2?0):** TL+PM named · roster locked · license cleared in writing · cloud GPU live · appliances ordered with fallback · bootstrap data in hand · annotation stack running · readiness thresholds written.

---

## 3. Workstream map — where every "extra" lives

```mermaid
flowchart TB
    subgraph cross [Cross-cutting tracks: run all 26 weeks]
        DATA["Data: labeling, isolation, provenance, realism metrics"]
        MLOPS["MLOps/Platform: registry, NIM, observability, OTA, DR, metering"]
        SECT["Security/Compliance: RBAC, audit, signing, certs, red-team"]
        COMM["Commercial: positioning, pricing, demo sandbox, ROI calc"]
    end
    subgraph pods [Delivery pods]
        F["Factory #1"]
        B["Brain #2"]
    end
    DATA --> F
    MLOPS --> F
    MLOPS --> B
    SECT --> B
    COMM --> B
    F -->|"model as NIM"| B
    B -->|"misses + edge cases"| F
```

| Cross-cutting track | Owner | Part D items folded in |
|---|---|---|
| Data | DE | D1.1 privacy-safe feedback, D1.2 labeling, D1.3 thresholds, D1.4 realism metrics |
| MLOps / Platform | MLO | D1.8 airgap updates, D3.1 model cards, D3.2 canary+rollback, D3.3 DR, D3.4 metering, D3.5 telemetry, D2.4 perception cache, D2.5 drift triggers, D2.6 eval-in-CI |
| Security / Compliance | SEC | D4.1 cert roadmap, D4.2 red-team, D4.3 signing+SBOM, D4.4 pen-test, D2.3 kill-switch |
| Commercial | PM/SE | D1.7 Ultra cost model, D5.1 positioning, D5.2 demo sandbox, D5.3 onboarding, D5.4 ROI calc, D5.5 marketplace, D5.6 branding, D3.6 SLA |

---

## 4. Critical path (the spine that everything hangs off)

```mermaid
flowchart LR
    cluster["GPU cluster + registry"] --> models["Both model families running"]
    models --> slice["ONE vertical: real data in + first synthetic set"]
    slice --> train["Train on real+synthetic; eval uplift (Gate A, Wk8)"]
    train --> seam["Publish model as NIM; Brain consumes it"]
    seam --> task["Brain multi-step task w/ audit (Gate B, Wk12)"]
    task --> qc["Joint Vision-QC demo (Gate C, Wk16)"]
    qc --> pilot["On-prem pilot hits KPI (Gate D, Wk24)"]
```

Anything **not on this path** (extra verticals, the 3 algorithm plays, Engines 4/5) waits until after Gate D. Protect the path.

---

## 5. Phase-by-phase execution

### Phase 0 — Foundations (Weeks 0–4)
**Goal:** both model families run, the shared platform exists, perceive?reason loop works end-to-end on a toy task.

**Shared / Platform (MLO, FS, SEC)**
1. Provision Kubernetes + Argo CD; namespaces per pod + per tenant pattern. — *MLO*
2. Stand up the **shared spine**: MLflow (model registry) + DVC/lakeFS (dataset versioning), MinIO/S3, Postgres + pgvector, Redis, Triton/Dynamo, Prometheus/Grafana. — *MLO*
3. CI/CD skeleton: build ? test ? scan ? deploy; wire **container scanning + artifact signing (cosign) + SBOM** from the first pipeline. `[D4.3]` — *SEC/MLO*
4. **RBAC + immutable audit skeleton** — port ABC Nexus Phase 7 verbatim; every service authenticates through it. — *SEC*

**Factory (FAC, DE)**
5. Deploy Cosmos Predict 2.5 (2B first) + Cosmos Reason 2 on the cluster; reproduce a sample generation end-to-end. — *FAC*
6. Wire the **eval harness scaffold** now (held-out real set in, metrics out) even before there's a model to grade. — *FAC/DE*

**Brain (BRN, PER)**
7. Deploy Nemotron Nano Omni + Super as **NIM microservices**; confirm Triton serving + continuous batching. — *MLO/PER*
8. Build the **basic perceive?reason loop**: feed an image/clip ? Nano Omni ? Super returns a structured answer. — *BRN/PER*
9. Stand up the **model router/gateway** stub in front of Nano/Super/Ultra (routing logic can be trivial at first). `[D2.1]` — *BRN*

**Cross-cutting kickoffs**
10. SEC opens the **certification roadmap** (SOC 2 Type II / ISO 27001 plan; HIPAA BAA + DPDP/RBI mapping templates). `[D4.1]` — *SEC*
11. PM opens the **Ultra cost model** + the **competitive positioning** one-pager. `[D1.7][D5.1]` — *PM*

**Exit gate (Phase 0):** Cosmos generates a sample · Nemotron answers via NIM · perceive?reason loop runs · registry + RBAC + audit + signed CI all live.

---

### Phase 1 — Vertical slice (Weeks 4–8)
**Goal:** the chosen vertical has real data flowing, a first synthetic set generated, and the Brain does a real (if narrow) tool-calling demo. **Hit Gate A.**

**Factory (FAC, DE)**
1. Lock the vertical (weld/casting/surface-defect QC). Ingest + label the real seed set via the annotation stack; record IAA. `[D1.2]` — *DE*
2. Set up **per-tenant data isolation** (namespace per client) + **provenance tagging** (generator + seed on every synthetic sample). `[D1.1]` — *DE*
3. Generate the **first synthetic set** with Cosmos Predict (2B for iteration); use Cosmos Reason to auto-label + auto-reject implausible samples. — *FAC*
4. Implement **synthetic-realism metrics** (FID/KID, distribution distance, per-class uplift curves) in the eval harness. `[D1.4]` — *FAC/DE*

**Brain (BRN, PER, FS)**
5. Build **RAG over manuals/SOPs** (pgvector + long-context). — *BRN*
6. Implement **tool-calling with strict JSON-schema validation + retries** on every call. `[D2.2]` — *BRN*
7. First **multimodal demo**: video + voice ? a structured action proposal. — *PER/BRN*
8. Build the **action kill-switch + dry-run/simulate-only mode** before any tool can actuate anything physical. `[D2.3]` — *BRN/SEC*

**Shared**
9. Shared **console shell** (jobs/datasets/eval views) + secrets/identity wiring. — *FS/MLO*
10. First-class **ingestion connectors** started: RTSP/GenICam (cameras) for QC now; OPC-UA/Modbus, DICOM, S3/SFTP stubbed. `[D2.7]` — *MLO/DE*

**Exit gate / GATE A (Wk 8):** **synthetic data measurably improves a model** vs real-only baseline on the held-out real set, proven with the realism + uplift metrics.

---

### Phase 2 — Train & serve (Weeks 8–12)
**Goal:** a trained, eval-gated defect model; an audited agent that plans?tool?acts; installable on-prem. **Hit Gate B.**

**Factory (FAC, DE)**
1. Train the defect model on real+synthetic; tune the synthetic-to-real ratio (target proof: e.g. 300 real + 10k synthetic ? 5k real). — *FAC*
2. **Eval-as-gate wired into CI** `[D2.6]`: no model artifact is registered unless it clears the readiness threshold from §2.5. — *FAC/MLO*
3. Auto-generate **model cards + dataset datasheets** on every registered version. `[D3.1]` — *MLO*

**Brain (BRN)**
4. **Agent orchestration**: plan ? tool ? act, using Temporal/graph-style orchestration; **audit every step** through the Phase-7 chain. — *BRN/SEC*
5. Make the **model router** real: route by task complexity to the cheapest capable model (Nano?Super?Ultra). `[D2.1]` — *BRN*

**Shared / Platform**
6. **On-prem installer v0** (Helm / airgap). — *MLO*
7. Define the **airgap update mechanism** (signed bundle on media / one-way sync). `[D1.8]` — *MLO/SEC*
8. Stand up **drift monitors** with explicit **retraining triggers** that auto-open a Factory generation job. `[D2.5]` — *MLO*
9. Begin **billing/metering** instrumentation (per-GPU-hour, per-agent, per-seat). `[D3.4]` — *MLO/FS*

**Exit gate / GATE B (Wk 12):** **Brain completes a real multi-step task with full audit**; defect model is registered only via the CI eval gate.

---

### Phase 3 — Integrate the seam (Weeks 12–16)
**Goal:** the closed loop works: Factory model ? registry ? Brain consumes it ? Brain calls Cosmos Reason as a tool ? misses feed back. Demo Engine #3. **Hit Gate C.**

**The seam, step by step**
1. Factory **publishes** the trained model to the shared registry as a **NIM**. — *FAC/MLO*
2. Brain **pulls that NIM** and runs it at inference. — *BRN/MLO*
3. Brain calls **Cosmos Reason 2 as a "physical-reasoning tool"** for live scene understanding / predict-before-act. — *BRN*
4. **Privacy-safe feedback path** `[D1.1]`: runtime misses/edge-cases flow back to the Factory as **failure prompts / metadata / embeddings only — never raw client data** (or via on-site/federated retrain). — *DE/BRN*

**Engine #3 — Vision-QC demo (the proof point)**
5. Stitch #1 + #2 into the **QC?work-order loop**: camera ? perceive ? defect model ? decide ? create CMMS work order ? audit. — *FS/BRN*
6. Write the **"golden path" runbook** as you go (see §7) so the next client is copy-paste. `[D6.1]` — *PM/SE*

**Cross-cutting**
7. **Reference architecture diagrams** per appliance tier (S/M/hybrid). `[D6.4]` — *TL*
8. Stand up the **hosted, sanitized prospect demo sandbox** from the Engine #3 build. `[D5.2]` — *SE/FS*

**Exit gate / GATE C (Wk 16):** **joint Vision-QC demo runs end-to-end** with the closed loop and full audit.

---

### Phase 4 — Pilot prep / hardening (Weeks 16–20)
**Goal:** production-grade quality, security, and a signed pilot.

**Factory**
1. **Sim-to-real with Cosmos Transfer 2.5** (lighting/weather/wear variants) + targeted rare edge cases; re-validate on held-out real. — *FAC*

**Brain / Platform**
2. **Harden + latency-tune** (FP4) toward sub-second perception; load/concurrency test per appliance tier. — *PER/MLO*
3. **Perception caching** for repeated/static scenes to cut GPU cost. `[D2.4]` — *BRN*
4. **Canary / staged rollout + one-click rollback** for OTA model updates. `[D3.2]` — *MLO*
5. **Backup/DR** for on-prem appliances (spare-unit + restore-from-registry). `[D3.3]` — *MLO*
6. **Telemetry with explicit opt-in/opt-out** for on-prem. `[D3.5]` — *MLO/SEC*

**Security (the wedge — make it real before go-live)**
7. **Agent red-teaming / prompt-injection testing** (esp. injection via ingested docs). `[D4.2]` — *SEC*
8. **Pen-test** the full appliance + API surface. `[D4.4]` — *SEC*
9. **Security review** sign-off gate. — *SEC/TL*

**Commercial**
10. Pick **1–2 design-partner pilots**; sign the **SOW** (success criteria: defect-escape < 0.1%, uplift proven, QC?work-order with audit, ROI < 90 days). — *PM/SE*
11. Build the **sales ROI calculator** + draft **pricing** + **engine branding**. `[D5.4][D5.6]` — *PM/SE*
12. Define **SLA + support tiers** ("2am line-down" model). `[D3.6]` — *PM/SEC*

**Exit gate (Phase 4):** security review + pen-test passed · pilot SOW signed · DR + rollback + telemetry in place.

---

### Phase 5 — Live pilot (Weeks 20–26)
**Goal:** the Brain runs on-prem at the client, retrains on their line, and hits the KPI. **Hit Gate D.** Lock pricing + case study + v1 GA plan.

1. **Deploy the Brain on-prem** at the pilot site via the airgap installer; verify RBAC/audit/telemetry consent. — *MLO/SEC*
2. **Generate client-specific synthetic data**; **retrain on their line** through the Factory; ship updates via canary/rollback. — *FAC/MLO*
3. Run the **QC?work-order loop in production**; collect metrics against the SOW KPIs. — *SE/BRN*
4. **Gate D review (Wk 24):** pilot hits target KPI. — *PM/TL*
5. Lock **pricing** (Factory ~$60–200K/yr + usage; Brain ~$60–180K/yr; bundled engine fee), publish the **case study**, write the **v1 GA plan**. — *PM*

**Exit gate / GATE D (Wk 24, confirmed by Wk 26):** **pilot hits KPI** · pricing locked · case study done · GA plan approved.

---

## 6. The four cross-cutting tracks (continuous, all 26 weeks)

These never "finish" inside a phase — they're standing responsibilities with their own backlog lane.

- **Data (DE).** Labeling SOP + IAA ? isolation + provenance ? realism/uplift metrics ? privacy-safe feedback loop. Owns the answer to "is the synthetic data good and is it legal/safe to learn from runtime misses?"
- **MLOps/Platform (MLO).** Registry + versioning, NIM packaging, observability, eval-in-CI, drift?retrain triggers, OTA canary/rollback, DR, metering, airgap updates. Owns "one deployment story for cloud / on-prem / airgap."
- **Security/Compliance (SEC).** RBAC + immutable audit on every perceive/decide/act, signing + SBOM, kill-switch, red-team, pen-test, certification roadmap. Owns "regulated buyers can say yes."
- **Commercial (PM/SE).** Positioning, pricing, demo sandbox, onboarding playbook + partner agreement, ROI calculator, SLA, branding, marketplace strategy. Owns "engines are paid for before app revenue."

---

## 7. Golden-path runbook — Vision-QC (weld), end to end `[D6.1]`

The canonical "do exactly this for each new client." Document it once during Phase 3; reuse forever.

1. **Intake.** Pull camera footage (RTSP/GenICam) into the tenant's isolated namespace. — *DE*
2. **Curate.** NeMo/Cosmos Curator dedupes, filters, finds rare scenarios. — *FAC*
3. **Label seed set.** A few hundred real samples in CVAT/Label Studio per the SOP; record IAA. — *DE*
4. **Generate.** Cosmos Predict creates synthetic + edge cases; Transfer adds lighting/wear variation; Reason auto-labels + rejects implausible. — *FAC*
5. **Validate synthetic.** Realism metrics (FID/KID) + per-class uplift vs real-only baseline. — *FAC*
6. **Train + gate.** Train defect model; CI eval gate enforces the readiness threshold. — *FAC/MLO*
7. **Publish.** Register model as a NIM with auto-generated model card. — *MLO*
8. **Deploy Brain.** Brain pulls the NIM on the on-prem appliance. — *MLO*
9. **Run the loop.** Camera ? perceive ? defect model ? decide (dry-run first) ? create CMMS work order ? audit every step. — *BRN/FS*
10. **Improve.** Misses flow back as failure prompts ? new generation job (privacy-safe). — *DE/FAC*

**Per-line acceptance:** defect-escape < 0.1%, synthetic uplift proven, full audit trail, ROI < 90 days.

---

## 8. Environments, repo layout & how to set up `[D6.5]`

**Environments:** `dev` (shared cluster) ? `staging` (mirrors an appliance) ? `appliance` (client on-prem, possibly airgapped). Promote by signed artifact only.

**Suggested monorepo layout:**
```
/platform        # k8s manifests, Argo apps, Helm charts, airgap installer
/factory         # curation, generation, post-train, eval harness
/brain           # perception, agent orchestration, router, tools/connectors
/shared          # RBAC+audit lib, model registry client, SDK, console (React)
/eval            # held-out sets, thresholds, eval-in-CI jobs
/runbooks        # golden-path, DR, airgap-update, support
/infra           # IaC for cloud GPU + registries + secrets
```

**Bring-up order (first cluster):** k8s ? Argo CD ? Vault/secrets ? MinIO + Postgres(pgvector) + Redis ? MLflow + DVC ? Triton/NIM ? Prometheus/Grafana ? RBAC+audit ? CI with scan/sign/SBOM. Only then deploy models.

**SDK contract:** version it semantically and keep it backward-compatible; ship a docs site + quickstart so app teams (and clients) self-serve.

---

## 9. Week-0 decision log (resolve these in the first kickoff)

| Decision | Default | Owner |
|---|---|---|
| Exact vertical | Weld / casting / surface-defect QC | PM |
| Cloud GPU vendor | CoreWeave or Lambda (rent first) | MLO |
| Buy DGX trigger | Only after steady utilization (~Phase 3) | TL |
| Ultra strategy | Hybrid: perception on-prem, Ultra central; lean on Super FP4 `[D1.7]` | TL |
| Readiness thresholds | Per §2.5 numbers `[D1.3]` | PM/TL |
| Engine names | TBD (branding task) `[D5.6]` | PM |
| File IP or not | Decide per play `[D5.8]` | TL/Legal |

---

## 10. Risk burn-down (when each top risk must be retired)

| Risk | Retired by | How |
|---|---|---|
| License doesn't permit resale `[D1.5]` | Phase ?2?0 | Written legal sign-off |
| Hardware lead time `[D1.6]` | Phase ?2?0 | Order early + H100/L40S fallback |
| Sim-to-real gap | Gate A (Wk 8) | Held-out real validation + realism metrics |
| Synthetic privacy leak `[D1.1]` | Phase 3 | Metadata/embeddings-only feedback or federated |
| Agent does something unsafe `[D2.3]` | Phase 1 | Kill-switch + dry-run before any actuation |
| Ultra too heavy `[D1.7]` | Phase 2 | Router + hybrid central Ultra |
| Prompt injection `[D4.2]` | Phase 4 | Red-team before go-live |
| Scope creep | Continuous | One-vertical rule until Gate D |

---

## 11. Beyond the MVP — how to sequence the rest

Only start after Gate D. Each reuses the two engines + the shared spine.

1. **Engine #3 (Vision-QC)** — already the pilot; productize + sell into more lines.
2. **Engine #4 (Robot / VLA studio)** `[D7.1]` — Isaac Lab sim-to-real, teleop data collection, VLA policy training on the Factory; the differentiated flagship.
3. **Engine #5 (Humanoid)** `[D7.1]` — co-funded lighthouse once #4's stack is proven.
4. **Algorithm plays (8–16 wks each), layered on Engine #2:**
   - B1 Private Expert SLM Factory — distillation + LoRA/QLoRA + NVFP4; flagship: bank AML analyst on one GPU.
   - B2 Causal & Prescriptive Decision Engine — DoWhy/EconML + uplift + MILP/OR-Tools, surfaced in ABC Analytics.
   - B3 Graph Intelligence — entity resolution + temporal GNN, sub-300ms (Flink + Memgraph + Triton).
5. **New revenue lines:** Synthetic-data-as-a-service (sell datasets standalone) `[D7.3]`; promote **Federated Learning** to a 4th standalone play for regulated markets `[D7.2]`; launch the **pre-built vertical model marketplace** `[D5.5]`.

---

## 12. Master checklist (one screen)

**Mobilize (?2?0):** TL+PM · roster · license cleared · cloud GPU · appliances ordered + fallback · bootstrap data · annotation stack · readiness thresholds.
**P0 Foundations:** cluster+spine · signed CI+SBOM · RBAC/audit · Cosmos sample · Nemotron NIM · perceive?reason · router stub · cert roadmap opened.
**P1 Vertical slice ? Gate A:** vertical locked · real data labeled · isolation+provenance · first synthetic + realism metrics · RAG · schema-validated tools · kill-switch/dry-run · console shell · camera connector.
**P2 Train & serve ? Gate B:** trained model · eval-in-CI · model cards · agent plan?tool?act+audit · real router · installer v0 · airgap updates · drift?retrain · metering.
**P3 Integrate ? Gate C:** publish NIM · Brain consumes · Cosmos-Reason-as-tool · privacy-safe feedback · QC?work-order demo · golden-path runbook · ref-arch diagrams · demo sandbox.
**P4 Pilot prep:** Transfer sim-to-real · FP4 latency · perception cache · canary+rollback · DR · telemetry consent · red-team · pen-test · SOW signed · ROI calc · pricing draft · SLA.
**P5 Live pilot ? Gate D:** on-prem deploy · client retrain · prod loop · KPI hit · pricing locked · case study · v1 GA plan.

---

*Execution companion to `BuildPlan_Extended.md`. Inline `[Dx.y]` tags map every "extra" to the phase where it is built. Track status in the Notion Roadmap + Backlog and the canvas dashboard.*
