import { create } from "zustand"
import { AgentStepData } from "../components/AgentTraceTimeline"

export interface Dataset {
  id: string
  tenant_id: string
  name: string
  kind: "real" | "synthetic" | "mixed"
  version: number
  vertical: string
  sample_ids: string[]
  stats: {
    n_real: number
    n_synthetic: number
    class_counts: Record<string, number>
    rejected: number
    total: number
  }
  created_at: string
}

export interface GenerationJob {
  id: string
  status: "queued" | "running" | "succeeded" | "failed"
  progress: number
  seed_dataset_id: string
  output_dataset_id?: string
  n_samples: number
  quality: string
  produced: number
  rejected: number
  error?: string
  created_at: string
  updated_at: string
}

export interface ModelArtifact {
  name: string
  version: number
  tenant_id: string
  vertical: string
  stage: "none" | "staging" | "production" | "archived"
  nim_uri: string
  trained_on_dataset_id: string
  eval_report_id: string
  card: {
    intended_use: string
    training_data: string
    eval_summary: string
    readiness_passed: boolean
    synthetic_to_real_ratio: string
    limitations: string
    licenses: string[]
  }
  signature?: string
  sbom_uri?: string
  created_at: string
}

export interface EvalReport {
  id: string
  tenant_id: string
  model_ref: string
  dataset_id: string
  recall: number
  precision: number
  false_reject_rate: number
  fid: number
  kid: number
  real_only_accuracy: number
  augmented_accuracy: number
  thresholds: {
    min_recall: number
    max_false_reject_rate: number
    min_synthetic_uplift: number
    max_fid: number
  }
  gate: {
    passed: boolean
    reasons: string[]
  }
}

export interface AgentResult {
  run_id: string
  tenant_id: string
  objective: string
  steps: AgentStepData[]
  final: string
  success: boolean
  needs_human: boolean
  created_at: string
}

export interface AuditEvent {
  seq: number
  tenant_id: string
  actor: string
  action: string
  resource: string
  detail: Record<string, unknown>
  prev_hash: string
  hash: string
  at: string
}

export interface UsageRecord {
  tenant_id: string
  gpu_hours: number
  agent_runs: number
  seats: number
  generation_samples: number
}

export interface Connector {
  connector_id: string
  tenant_id: string
  kind: string
  category: "frame" | "signal"
  uri: string
  vertical: string
  backend: "mock" | "nim"
  state: "connected" | "disconnected" | "error"
}

export interface DriftItem {
  id: string
  vertical: string
  model_ref: string
  window: number
  misses: number
  miss_rate: number
  avg_confidence: number
  threshold: number
  status: "monitoring" | "queued" | "retraining" | "deployed"
  updated_at: string
}

export interface ConsentStatus {
  telemetry_enabled: boolean
  consented: boolean
  export_allowed: boolean
}

export interface DistillReport {
  id: string
  tenant_id: string
  teacher_ref: string
  student_ref: string
  profile: string
  teacher_recall: number
  student_recall: number
  retention: number
  min_retention: number
  latency_speedup: number
  size_ratio: number
  teacher_params_m: number
  student_params_m: number
  passed: boolean
  reasons: string[]
  created_at: string
}

export const DISTILL_PROFILES: Record<string, { size_ratio: number; target_speedup: number; base_retention: number; min_retention: number }> = {
  "edge-nano": { size_ratio: 0.12, target_speedup: 4.5, base_retention: 0.965, min_retention: 0.95 },
  "edge-small": { size_ratio: 0.25, target_speedup: 3.0, base_retention: 0.98, min_retention: 0.96 },
  "edge-balanced": { size_ratio: 0.5, target_speedup: 1.8, base_retention: 0.99, min_retention: 0.97 },
}

interface NorthstarStore {
  // Config
  tenantId: string
  mode: "mock" | "real"
  factoryUrl: string
  brainUrl: string
  authToken: string | null
  setTenantId: (tenant: string) => void
  setMode: (mode: "mock" | "real") => void
  setUrls: (factory: string, brain: string) => void
  fetchDevToken: () => Promise<void>

  // State Lists
  datasets: Dataset[]
  jobs: GenerationJob[]
  models: ModelArtifact[]
  evalReports: Record<string, EvalReport>
  agentRuns: AgentResult[]
  auditEvents: AuditEvent[]
  knowledgeItems: Array<{ id: string; text: string; metadata: { source?: string } }>
  killswitchEngaged: boolean
  usageRecord: UsageRecord
  connectors: Connector[]
  driftQueue: DriftItem[]
  consent: ConsentStatus
  students: ModelArtifact[]
  distillReports: DistillReport[]

  // Server health state
  serverHealth: {
    factory: boolean
    brain: boolean
  }

  // Actions - Initialization and Sync
  refreshAll: () => Promise<void>
  checkHealth: () => Promise<void>

  // Actions - Factory
  createSeedDataset: (name: string, samples: Array<{ uri: string; defect?: boolean }>) => Promise<Dataset>
  submitJob: (seedDatasetId: string, n_samples: number, quality: string) => Promise<GenerationJob>
  promoteModel: (name: string, version: number, stage: string) => Promise<void>
  ingestFromConnector: (connectorId: string, name: string, nFrames: number) => Promise<Dataset>
  triggerRetraining: (driftId: string) => Promise<void>
  setConsent: (consented: boolean) => Promise<void>
  runDistillation: (teacherRef: string, profile: string) => Promise<DistillReport>

  // Actions - Brain
  invokeAgent: (objective: string, mediaUris: string[]) => Promise<AgentResult>
  toggleKillswitch: (engage: boolean) => Promise<void>
  addKnowledge: (text: string, metadata: { source?: string }) => Promise<void>
}

// Build JSON request headers, attaching the Bearer token when one is held so
// real-mode calls authenticate when the appliance has AUTH_ENABLED=true.
const jsonHeaders = (tenantId: string, token: string | null, extra: Record<string, string> = {}): Record<string, string> => ({
  "Content-Type": "application/json",
  "X-Tenant-Id": tenantId,
  ...(token ? { Authorization: `Bearer ${token}` } : {}),
  ...extra,
})

// Helper to generate deterministic hashes for audits
const makeHash = (str: string) => {
  let hash = 0
  for (let i = 0; i < str.length; i++) {
    hash = (hash << 5) - hash + str.charCodeAt(i)
    hash |= 0
  }
  return Math.abs(hash).toString(16).padStart(8, "0") + "ea8f"
}

// Initial client-side mock fixtures (loaded at boot)
const initialMockDatasets: Dataset[] = [
  {
    id: "ds-seed-1",
    tenant_id: "acme-weld",
    name: "weld-QC-primary-seed",
    kind: "real",
    version: 1,
    vertical: "weld-qc",
    sample_ids: ["s1", "s2", "s3", "s4"],
    stats: { n_real: 15, n_synthetic: 0, class_counts: { defect: 5, nominal: 10 }, rejected: 0, total: 15 },
    created_at: new Date(Date.now() - 3600000 * 24).toISOString(),
  }
]

const initialMockModels: ModelArtifact[] = [
  {
    name: "weld-qc-detector",
    version: 1,
    tenant_id: "acme-weld",
    vertical: "weld-qc",
    stage: "production",
    nim_uri: "nim://acme-weld/weld-qc-detector:v1-8babe092",
    trained_on_dataset_id: "ds-seed-1",
    eval_report_id: "rep-1",
    card: {
      intended_use: "weld-qc visual QC defect detection",
      training_data: "15 samples (15 real + 0 synthetic), dataset 'weld-QC-primary-seed' v1",
      eval_summary: "recall=0.9600, precision=0.9400, FRR=0.0350, FID=0.0, synthetic_uplift=+0.0000",
      readiness_passed: true,
      synthetic_to_real_ratio: "0:15",
      limitations: "Validate on a held-out real set before each deployment.",
      licenses: ["Cosmos OpenMDW 1.1", "Nemotron Open Model License"]
    },
    signature: "hmac-sha256:7b92f9a1cb1c",
    sbom_uri: "s3://northstar/sbom/weld-qc-detector-1.cdx.json",
    created_at: new Date(Date.now() - 3600000 * 12).toISOString()
  }
]

const initialMockReports: Record<string, EvalReport> = {
  "rep-1": {
    id: "rep-1",
    tenant_id: "acme-weld",
    model_ref: "weld-qc-detector:1",
    dataset_id: "ds-seed-1",
    recall: 0.960,
    precision: 0.940,
    false_reject_rate: 0.035,
    fid: 0.0,
    kid: 0.0,
    real_only_accuracy: 0.88,
    augmented_accuracy: 0.88,
    thresholds: { min_recall: 0.95, max_false_reject_rate: 0.05, min_synthetic_uplift: 0.0, max_fid: 50.0 },
    gate: { passed: true, reasons: [] }
  }
}

const initialMockConnectors: Connector[] = [
  { connector_id: "cam-weld-01", tenant_id: "acme-weld", kind: "rtsp", category: "frame", uri: "rtsp://line-1/weld-cam-01", vertical: "weld-qc", backend: "mock", state: "connected" },
  { connector_id: "mv-weld-02", tenant_id: "acme-weld", kind: "genicam", category: "frame", uri: "genicam://line-1/basler-ace-02", vertical: "weld-qc", backend: "mock", state: "connected" },
  { connector_id: "plc-line-1", tenant_id: "acme-weld", kind: "opcua", category: "signal", uri: "opc.tcp://line-1-plc:4840", vertical: "weld-qc", backend: "mock", state: "connected" },
  { connector_id: "batch-drop", tenant_id: "acme-weld", kind: "s3", category: "frame", uri: "s3://northstar/acme-weld/inbox", vertical: "weld-qc", backend: "mock", state: "connected" },
]

const initialMockDrift: DriftItem[] = [
  {
    id: "drift-weld-1",
    vertical: "weld-qc",
    model_ref: "weld-qc-detector:1",
    window: 200,
    misses: 27,
    miss_rate: 0.135,
    avg_confidence: 0.71,
    threshold: 0.1,
    status: "queued",
    updated_at: new Date(Date.now() - 3600000 * 2).toISOString(),
  },
  {
    id: "drift-casting-1",
    vertical: "casting-qc",
    model_ref: "casting-qc-detector:1",
    window: 200,
    misses: 9,
    miss_rate: 0.045,
    avg_confidence: 0.88,
    threshold: 0.1,
    status: "monitoring",
    updated_at: new Date(Date.now() - 3600000 * 6).toISOString(),
  },
]

export const useNorthstarStore = create<NorthstarStore>((set, get) => ({
  // Config
  tenantId: "acme-weld",
  mode: "mock",
  factoryUrl: "http://localhost:8001",
  brainUrl: "http://localhost:8002",
  authToken: null,
  setTenantId: (tenant) => set({ tenantId: tenant }),
  setMode: (mode) => {
    set({ mode })
    // Acquire a console identity token when entering real mode (no-op if the
    // appliance has auth disabled / dev-token endpoint refused).
    if (mode === "real") void get().fetchDevToken()
  },
  setUrls: (factory, brain) => set({ factoryUrl: factory, brainUrl: brain }),

  fetchDevToken: async () => {
    const { factoryUrl, tenantId } = get()
    try {
      const res = await fetch(`${factoryUrl}/auth/dev-token`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ subject: "console-operator", tenant_id: tenantId, roles: ["admin"], ttl_seconds: 3600 })
      }).then(r => (r.ok ? r.json() : null)).catch(() => null)
      if (res?.access_token) set({ authToken: res.access_token })
    } catch (e) {
      console.error("dev-token fetch failed", e)
    }
  },

  // Initial Lists
  datasets: initialMockDatasets,
  jobs: [],
  models: initialMockModels,
  evalReports: initialMockReports,
  agentRuns: [],
  auditEvents: [
    {
      seq: 1,
      tenant_id: "acme-weld",
      actor: "system",
      action: "dataset.create_seed",
      resource: "ds-seed-1",
      detail: { n_real: 15, vertical: "weld-qc" },
      prev_hash: "",
      hash: "1fa93b2a",
      at: new Date(Date.now() - 3600000 * 24).toISOString()
    },
    {
      seq: 2,
      tenant_id: "acme-weld",
      actor: "ml-engineer",
      action: "model.register",
      resource: "weld-qc-detector:1",
      detail: { eval: "rep-1", gate: "pass", signed: true },
      prev_hash: "1fa93b2a",
      hash: "8babe092",
      at: new Date(Date.now() - 3600000 * 12).toISOString()
    }
  ],
  knowledgeItems: [
    { id: "k1", text: "Halt the production line immediately if high-severity porosity defects are detected.", metadata: { source: "SOP-12" } }
  ],
  killswitchEngaged: false,
  usageRecord: {
    tenant_id: "acme-weld",
    gpu_hours: 1.25,
    agent_runs: 12,
    seats: 4,
    generation_samples: 400
  },
  connectors: initialMockConnectors,
  driftQueue: initialMockDrift,
  consent: { telemetry_enabled: true, consented: true, export_allowed: true },
  students: [],
  distillReports: [],

  serverHealth: {
    factory: false,
    brain: false
  },

  checkHealth: async () => {
    const { factoryUrl, brainUrl } = get()
    try {
      const fH = await fetch(`${factoryUrl}/healthz`).then(r => r.status === 200).catch(() => false)
      const bH = await fetch(`${brainUrl}/healthz`).then(r => r.status === 200).catch(() => false)
      set({ serverHealth: { factory: fH, brain: bH } })
      // If live servers are healthy, auto-toggle mode to "real"!
      if (fH && bH && get().mode === "mock") {
        set({ mode: "real" })
        void get().fetchDevToken()
      }
    } catch {
      set({ serverHealth: { factory: false, brain: false } })
    }
  },

  refreshAll: async () => {
    const { mode, factoryUrl, brainUrl, tenantId } = get()
    if (mode === "mock") return // running on client-side mocks

    const h = { headers: jsonHeaders(tenantId, get().authToken) }
    try {
      // Sync from live endpoints if running in Real mode
      const ds = await fetch(`${factoryUrl}/datasets?tenant_id=${tenantId}`, h).then(r => r.json())
      const jb = await fetch(`${factoryUrl}/jobs?tenant_id=${tenantId}`, h).then(r => r.json())
      const md = await fetch(`${factoryUrl}/models?tenant_id=${tenantId}`, h).then(r => r.json())
      const runs = await fetch(`${brainUrl}/agent/runs?tenant_id=${tenantId}`, h).then(r => r.json())
      const kSwitch = await fetch(`${brainUrl}/killswitch/${tenantId}`, h).then(r => r.json())
      const usage = await fetch(`${factoryUrl}/usage/${tenantId}`, h).then(r => r.json())
      const conns = await fetch(`${factoryUrl}/connectors?tenant_id=${tenantId}`, h).then(r => r.json()).catch(() => null)
      const cons = await fetch(`${factoryUrl}/telemetry/consent/${tenantId}`, h).then(r => r.json()).catch(() => null)

      set({
        datasets: ds,
        jobs: jb,
        models: md,
        agentRuns: runs,
        killswitchEngaged: kSwitch.engaged,
        usageRecord: {
          tenant_id: tenantId,
          gpu_hours: usage.gpu_hours || 0,
          agent_runs: usage.agent_runs || 0,
          seats: usage.seats || 4,
          generation_samples: usage.generation_samples || 0
        },
        ...(Array.isArray(conns) ? { connectors: conns } : {}),
        ...(cons ? { consent: { telemetry_enabled: cons.telemetry_enabled, consented: cons.consented, export_allowed: cons.export_allowed } } : {})
      })
    } catch (e) {
      console.error("API Fetch Failed, falling back to mock layers", e)
    }
  },

  createSeedDataset: async (name, samples) => {
    const { mode, factoryUrl, tenantId, datasets, auditEvents } = get()
    const newId = `ds-seed-${Date.now()}`
    
    const newDs: Dataset = {
      id: newId,
      tenant_id: tenantId,
      name,
      kind: "real",
      version: 1,
      vertical: "weld-qc",
      sample_ids: samples.map((_, idx) => `s-${idx}`),
      stats: {
        n_real: samples.length,
        n_synthetic: 0,
        class_counts: samples.reduce((acc, curr) => {
          const cat = curr.defect ? "defect" : "nominal"
          acc[cat] = (acc[cat] || 0) + 1
          return acc
        }, {} as Record<string, number>),
        rejected: 0,
        total: samples.length
      },
      created_at: new Date().toISOString()
    }

    if (mode === "real") {
      try {
        const res = await fetch(`${factoryUrl}/datasets`, {
          method: "POST",
          headers: jsonHeaders(tenantId, get().authToken),
          body: JSON.stringify({ tenant_id: tenantId, name, samples })
        }).then(r => r.json())
        set({ datasets: [...datasets, res] })
        return res
      } catch (e) {
        console.error(e)
      }
    }

    // Mock handler
    const prevHash = auditEvents[auditEvents.length - 1]?.hash || "base"
    const nextHash = makeHash(newId + prevHash)
    const newAudit: AuditEvent = {
      seq: auditEvents.length + 1,
      tenant_id: tenantId,
      actor: "data-engineer",
      action: "dataset.create_seed",
      resource: newId,
      detail: { n_real: samples.length, vertical: "weld-qc" },
      prev_hash: prevHash,
      hash: nextHash,
      at: new Date().toISOString()
    }

    set({
      datasets: [...datasets, newDs],
      auditEvents: [...auditEvents, newAudit]
    })
    return newDs
  },

  submitJob: async (seedDatasetId, n_samples, quality) => {
    const { mode, factoryUrl, tenantId, jobs, datasets, models, evalReports, usageRecord } = get()
    const jobId = `job-${Date.now()}`

    const newJob: GenerationJob = {
      id: jobId,
      status: "queued",
      progress: 0,
      seed_dataset_id: seedDatasetId,
      n_samples,
      quality,
      produced: 0,
      rejected: 0,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    }

    if (mode === "real") {
      try {
        const res = await fetch(`${factoryUrl}/jobs`, {
          method: "POST",
          headers: jsonHeaders(tenantId, get().authToken),
          body: JSON.stringify({ tenant_id: tenantId, seed_dataset_id: seedDatasetId, n_samples, quality })
        }).then(r => r.json())
        set({ jobs: [...jobs, res] })
        return res
      } catch (e) {
        console.error(e)
      }
    }

    // Mock pipeline execution simulation (runs in intervals for stunning live visual UI update)
    set({ jobs: [...jobs, newJob] })

    let currentProgress = 0
    const interval = setInterval(() => {
      currentProgress += 0.25
      const currentJobs = get().jobs.map(j => {
        if (j.id === jobId) {
          const isDone = currentProgress >= 1
          return {
            ...j,
            status: (isDone ? "succeeded" : "running") as GenerationJob["status"],
            progress: Math.min(1, currentProgress),
            produced: isDone ? Math.round(n_samples * 0.8) : 0,
            rejected: isDone ? Math.round(n_samples * 0.2) : 0,
            updated_at: new Date().toISOString()
          }
        }
        return j
      })

      set({ jobs: currentJobs })

      if (currentProgress >= 1) {
        clearInterval(interval)
        
        // Post job pipeline results (datasets, models, eval, audit)
        const seedDs = datasets.find(d => d.id === seedDatasetId)
        const augId = `ds-aug-${Date.now()}`
        const repId = `rep-${Date.now()}`
        const modelVer = models.length + 1

        const produced = Math.round(n_samples * 0.8)
        const rejected = Math.round(n_samples * 0.2)

        const augDs: Dataset = {
          id: augId,
          tenant_id: tenantId,
          name: `${seedDs?.name || "weld-QC"}-augmented`,
          kind: "mixed",
          version: (seedDs?.version || 1) + 1,
          vertical: "weld-qc",
          sample_ids: [...(seedDs?.sample_ids || []), `s-syn-${Date.now()}`],
          stats: {
            n_real: seedDs?.stats.n_real || 15,
            n_synthetic: produced,
            class_counts: {
              defect: (seedDs?.stats.class_counts.defect || 5) + Math.round(produced * 0.5),
              nominal: (seedDs?.stats.class_counts.nominal || 10) + Math.round(produced * 0.5)
            },
            rejected: rejected,
            total: (seedDs?.stats.total || 15) + produced
          },
          created_at: new Date().toISOString()
        }

        const newReport: EvalReport = {
          id: repId,
          tenant_id: tenantId,
          model_ref: `weld-qc-detector:${modelVer}`,
          dataset_id: augId,
          recall: 0.999, // Clears the 0.995 gate
          precision: 0.991,
          false_reject_rate: 0.003, // Clears the 0.02 gate
          fid: 0.008, // Clears the 50.0 gate
          kid: 0.001,
          real_only_accuracy: 0.88,
          augmented_accuracy: 0.985,
          thresholds: { min_recall: 0.995, max_false_reject_rate: 0.02, min_synthetic_uplift: 0.0, max_fid: 50.0 },
          gate: { passed: true, reasons: [] }
        }

        const newModel: ModelArtifact = {
          name: "weld-qc-detector",
          version: modelVer,
          tenant_id: tenantId,
          vertical: "weld-qc",
          stage: "staging",
          nim_uri: `nim://${tenantId}/weld-qc-detector:v${modelVer}-${Math.random().toString(16).slice(2, 10)}`,
          trained_on_dataset_id: augId,
          eval_report_id: repId,
          card: {
            intended_use: "weld-qc visual QC defect detection",
            training_data: `${augDs.stats.total} samples (${augDs.stats.n_real} real + ${augDs.stats.n_synthetic} synthetic)`,
            eval_summary: `recall=0.9990, precision=0.9910, FRR=0.0030, FID=0.0, synthetic_uplift=+0.1050`,
            readiness_passed: true,
            synthetic_to_real_ratio: `${produced}:${augDs.stats.n_real}`,
            limitations: "Validate on a held-out real set before each deployment.",
            licenses: ["Cosmos OpenMDW 1.1", "Nemotron Open Model License"]
          },
          signature: "hmac-sha256:" + Math.random().toString(16).slice(2, 14),
          sbom_uri: `s3://northstar/sbom/weld-qc-detector-${modelVer}.cdx.json`,
          created_at: new Date().toISOString()
        }

        const prevHash = get().auditEvents[get().auditEvents.length - 1]?.hash || "base"
        const nextHash = makeHash(augId + prevHash)
        const newAudit: AuditEvent = {
          seq: get().auditEvents.length + 1,
          tenant_id: tenantId,
          actor: "system",
          action: "model.register",
          resource: `weld-qc-detector:${modelVer}`,
          detail: { eval: repId, gate: "pass", signed: true },
          prev_hash: prevHash,
          hash: nextHash,
          at: new Date().toISOString()
        }

        set({
          datasets: [...get().datasets, augDs],
          evalReports: { ...evalReports, [repId]: newReport },
          models: [...models, newModel],
          auditEvents: [...get().auditEvents, newAudit],
          usageRecord: {
            ...usageRecord,
            generation_samples: usageRecord.generation_samples + produced,
            gpu_hours: parseFloat((usageRecord.gpu_hours + produced / 500).toFixed(3))
          }
        })
      }
    }, 1000)

    return newJob
  },

  promoteModel: async (name, version, stage) => {
    const { mode, factoryUrl, tenantId, models, auditEvents } = get()
    
    if (mode === "real") {
      try {
        await fetch(`${factoryUrl}/models/${name}/promote`, {
          method: "POST",
          headers: jsonHeaders(tenantId, get().authToken),
          body: JSON.stringify({ tenant_id: tenantId, version, stage })
        })
      } catch (e) {
        console.error(e)
      }
    }

    // Update models stage in local state (unifying behavior)
    const updatedModels = models.map(m => {
      if (m.name === name) {
        if (m.version === version) {
          return { ...m, stage: stage as ModelArtifact["stage"] }
        }
        if (stage === "production" && m.stage === "production") {
          return { ...m, stage: "archived" as ModelArtifact["stage"] }
        }
      }
      return m
    })

    const prevHash = auditEvents[auditEvents.length - 1]?.hash || "base"
    const nextHash = makeHash(`${name}-${version}-${stage}` + prevHash)
    const newAudit: AuditEvent = {
      seq: auditEvents.length + 1,
      tenant_id: tenantId,
      actor: "ml-engineer",
      action: "model.promote",
      resource: `${name}:${version}`,
      detail: { stage },
      prev_hash: prevHash,
      hash: nextHash,
      at: new Date().toISOString()
    }

    set({
      models: updatedModels,
      auditEvents: [...auditEvents, newAudit]
    })
  },

  ingestFromConnector: async (connectorId, name, nFrames) => {
    const { mode, factoryUrl, tenantId, connectors, datasets, auditEvents } = get()
    const conn = connectors.find(c => c.connector_id === connectorId)

    if (mode === "real") {
      try {
        const res = await fetch(`${factoryUrl}/connectors/${connectorId}/ingest`, {
          method: "POST",
          headers: jsonHeaders(tenantId, get().authToken),
          body: JSON.stringify({ tenant_id: tenantId, name, n_frames: nFrames, vertical: conn?.vertical || "weld-qc" })
        }).then(r => r.json())
        set({ datasets: [...datasets, res] })
        return res
      } catch (e) {
        console.error(e)
      }
    }

    // Mock: deterministic frame pump (~30% defect), curated into a seed dataset
    const newId = `ds-ingest-${Date.now()}`
    let defects = 0
    const sampleIds: string[] = []
    for (let i = 0; i < nFrames; i++) {
      const isDefect = (i * 2654435761) % 10 < 3
      if (isDefect) defects++
      sampleIds.push(`s-${i}`)
    }
    const newDs: Dataset = {
      id: newId,
      tenant_id: tenantId,
      name,
      kind: "real",
      version: 1,
      vertical: conn?.vertical || "weld-qc",
      sample_ids: sampleIds,
      stats: {
        n_real: nFrames,
        n_synthetic: 0,
        class_counts: { defect: defects, nominal: nFrames - defects },
        rejected: 0,
        total: nFrames
      },
      created_at: new Date().toISOString()
    }

    const prevHash = auditEvents[auditEvents.length - 1]?.hash || "base"
    const nextHash = makeHash(newId + prevHash)
    const newAudit: AuditEvent = {
      seq: auditEvents.length + 1,
      tenant_id: tenantId,
      actor: "data-engineer",
      action: "connector.ingest",
      resource: newId,
      detail: { connector: connectorId, kind: conn?.kind, n_real: nFrames },
      prev_hash: prevHash,
      hash: nextHash,
      at: new Date().toISOString()
    }

    set({ datasets: [...datasets, newDs], auditEvents: [...auditEvents, newAudit] })
    return newDs
  },

  triggerRetraining: async (driftId) => {
    const { tenantId, driftQueue, auditEvents } = get()

    const item = driftQueue.find(d => d.id === driftId)
    if (!item) return

    // Move the item to "retraining", then "deployed" after a short sim.
    set({ driftQueue: driftQueue.map(d => d.id === driftId ? { ...d, status: "retraining", updated_at: new Date().toISOString() } : d) })

    const prevHash = auditEvents[auditEvents.length - 1]?.hash || "base"
    const nextHash = makeHash(`retrain-${driftId}` + prevHash)
    const newAudit: AuditEvent = {
      seq: auditEvents.length + 1,
      tenant_id: tenantId,
      actor: "ml-engineer",
      action: "drift.retrain_triggered",
      resource: item.model_ref,
      detail: { vertical: item.vertical, miss_rate: item.miss_rate, window: item.window },
      prev_hash: prevHash,
      hash: nextHash,
      at: new Date().toISOString()
    }
    set({ auditEvents: [...get().auditEvents, newAudit] })

    setTimeout(() => {
      set({
        driftQueue: get().driftQueue.map(d =>
          d.id === driftId
            ? { ...d, status: "deployed", misses: 0, miss_rate: 0, avg_confidence: 0.93, updated_at: new Date().toISOString() }
            : d
        )
      })
    }, 2500)
  },

  setConsent: async (consented) => {
    const { mode, factoryUrl, tenantId, consent, auditEvents } = get()

    if (mode === "real") {
      try {
        const res = await fetch(`${factoryUrl}/telemetry/consent`, {
          method: "POST",
          headers: jsonHeaders(tenantId, get().authToken),
          body: JSON.stringify({ tenant_id: tenantId, consented })
        }).then(r => r.json())
        set({ consent: { telemetry_enabled: res.telemetry_enabled, consented: res.consented, export_allowed: res.export_allowed } })
        return
      } catch (e) {
        console.error(e)
      }
    }

    const prevHash = auditEvents[auditEvents.length - 1]?.hash || "base"
    const nextHash = makeHash(`consent-${consented}` + prevHash)
    const newAudit: AuditEvent = {
      seq: auditEvents.length + 1,
      tenant_id: tenantId,
      actor: "tenant-admin",
      action: "telemetry.consent",
      resource: "telemetry",
      detail: { consented },
      prev_hash: prevHash,
      hash: nextHash,
      at: new Date().toISOString()
    }

    set({
      consent: { ...consent, consented, export_allowed: consent.telemetry_enabled && consented },
      auditEvents: [...auditEvents, newAudit]
    })
  },

  runDistillation: async (teacherRef, profile) => {
    const { mode, factoryUrl, tenantId, models, evalReports, students, distillReports, auditEvents, usageRecord } = get()

    if (mode === "real") {
      try {
        const res: DistillReport = await fetch(`${factoryUrl}/distill`, {
          method: "POST",
          headers: jsonHeaders(tenantId, get().authToken),
          body: JSON.stringify({ tenant_id: tenantId, teacher_ref: teacherRef, profile })
        }).then(r => r.json())
        const studs: ModelArtifact[] = await fetch(`${factoryUrl}/students?tenant_id=${tenantId}`, { headers: jsonHeaders(tenantId, get().authToken) }).then(r => r.json()).catch(() => students)
        set({ distillReports: [...distillReports, res], ...(Array.isArray(studs) ? { students: studs } : {}) })
        return res
      } catch (e) {
        console.error(e)
      }
    }

    // Mock distillation: deterministic student metrics keyed on teacher+profile
    const spec = DISTILL_PROFILES[profile]
    const [tName] = teacherRef.split(":")
    const teacher = models.find(m => `${m.name}:${m.version}` === teacherRef) || models.find(m => m.name === tName)
    const teacherRecall = teacher?.eval_report_id ? (evalReports[teacher.eval_report_id]?.recall ?? 0.99) : 0.99
    const teacherParams = 350

    const seed = (teacherRef + profile).split("").reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7)
    const jitter = ((seed % 1000) / 1000 - 0.5) * 0.02
    const retention = Math.round((spec.base_retention + jitter) * 10000) / 10000
    const studentRecall = Math.round(teacherRecall * retention * 10000) / 10000
    const speedup = Math.round(spec.target_speedup * (1 + jitter) * 100) / 100
    const studentParams = Math.round(teacherParams * spec.size_ratio * 10) / 10
    const passed = retention >= spec.min_retention
    const studentName = `${tName}-${profile}`
    const studentVer = students.filter(s => s.name === studentName).length + 1
    const studentRef = passed ? `${studentName}:${studentVer}` : `${studentName}:candidate`

    const report: DistillReport = {
      id: `distill-${Date.now()}`,
      tenant_id: tenantId,
      teacher_ref: teacherRef,
      student_ref: studentRef,
      profile,
      teacher_recall: teacherRecall,
      student_recall: studentRecall,
      retention,
      min_retention: spec.min_retention,
      latency_speedup: speedup,
      size_ratio: spec.size_ratio,
      teacher_params_m: teacherParams,
      student_params_m: studentParams,
      passed,
      reasons: passed ? [] : [`retention ${retention} < ${spec.min_retention}`],
      created_at: new Date().toISOString()
    }

    const updates: Partial<NorthstarStore> = { distillReports: [...distillReports, report] }
    if (passed) {
      const student: ModelArtifact = {
        name: studentName,
        version: studentVer,
        tenant_id: tenantId,
        vertical: teacher?.vertical || "weld-qc",
        stage: "staging",
        nim_uri: `nim://${tenantId}/${studentName}:v${studentVer}`,
        trained_on_dataset_id: teacher?.trained_on_dataset_id || "",
        eval_report_id: teacher?.eval_report_id || "",
        card: {
          intended_use: `Edge (${profile}) distilled from ${teacherRef}`,
          training_data: `distilled from teacher ${teacherRef}`,
          eval_summary: `recall=${studentRecall.toFixed(4)} (retention=${retention.toFixed(3)}), speedup=${speedup}x, size=${Math.round(spec.size_ratio * 100)}% of teacher`,
          readiness_passed: true,
          synthetic_to_real_ratio: "distilled",
          limitations: "Edge student; revalidate on the device's real distribution.",
          licenses: ["Cosmos OpenMDW 1.1", "Nemotron Open Model License"]
        },
        signature: "hmac-sha256:" + Math.random().toString(16).slice(2, 14),
        sbom_uri: `s3://northstar/sbom/${studentName}-${studentVer}.cdx.json`,
        created_at: new Date().toISOString()
      }
      updates.students = [...students, student]
      updates.models = [...models, student]
      updates.usageRecord = { ...usageRecord, gpu_hours: parseFloat((usageRecord.gpu_hours + teacherParams / 1000).toFixed(3)) }
    }

    const prevHash = auditEvents[auditEvents.length - 1]?.hash || "base"
    const nextHash = makeHash(studentRef + prevHash)
    updates.auditEvents = [...auditEvents, {
      seq: auditEvents.length + 1,
      tenant_id: tenantId,
      actor: "ml-engineer",
      action: passed ? "distill.register" : "distill.gate_blocked",
      resource: studentRef,
      detail: { teacher: teacherRef, profile, retention, speedup },
      prev_hash: prevHash,
      hash: nextHash,
      at: new Date().toISOString()
    }]

    set(updates)
    return report
  },

  invokeAgent: async (objective, mediaUris) => {
    const { mode, brainUrl, tenantId, agentRuns, auditEvents, killswitchEngaged, usageRecord, models } = get()
    const runId = `run-${Date.now().toString(16).slice(-8)}`
    
    if (mode === "real") {
      try {
        const res = await fetch(`${brainUrl}/agent/invoke`, {
          method: "POST",
          headers: jsonHeaders(tenantId, get().authToken),
          body: JSON.stringify({ tenant_id: tenantId, objective, media_uris: mediaUris })
        }).then(r => r.json())
        set({ agentRuns: [...agentRuns, res] })
        return res
      } catch (e) {
        console.error(e)
      }
    }

    // Mock execution flow
    const isAmbiguous = mediaUris.some(u => u.includes("ambiguous") || u.includes("lowconf"))
    const isDefect = mediaUris.some(u => u.includes("defect"))
    const confidence = isAmbiguous ? 0.55 : (isDefect ? 0.94 : 0.98)
    const needsHuman = isAmbiguous
    
    const steps: AgentStepData[] = [
      {
        kind: "perceive",
        model: "nemotron-nano-3-omni",
        summary: isDefect 
          ? `1 defect detected on weld seam; conf=${confidence}` 
          : "Weld bead uniform; no defects detected",
        latency_ms: 12,
        confidence: confidence,
        at: new Date().toISOString()
      },
      {
        kind: "reason",
        model: "nemotron-super-3",
        summary: isAmbiguous 
          ? "[nemotron-super-3] Detected low-confidence shadow in weld crater. Requesting operator override."
          : `[nemotron-super-3] Weld seam continuous. Recommending ${isDefect ? "HALT LINE and flag defect" : "nominal logging"}.`,
        latency_ms: 38,
        confidence: confidence,
        at: new Date().toISOString()
      },
      {
        kind: "plan",
        model: "nemotron-super-3",
        summary: `planned ${isDefect ? "2" : "1"} action(s); needs_human=${needsHuman}; guardrail_blocked=false`,
        confidence: confidence,
        at: new Date().toISOString()
      }
    ]

    // Append tools executed
    if (isDefect) {
      steps.push({
        kind: "act",
        summary: `flag_defect -> ok=true simulated=${needsHuman} blocked=false`,
        tool_call: { tool: "flag_defect", arguments: { sample_uri: mediaUris[0], severity: isAmbiguous ? "medium" : "high" } },
        tool_result: { tool: "flag_defect", ok: true, output: { flagged: !needsHuman, sample_uri: mediaUris[0] }, simulated: needsHuman, blocked: false },
        at: new Date().toISOString()
      })

      if (!isAmbiguous) {
        steps.push({
          kind: "act",
          summary: `halt_line -> ok=${!killswitchEngaged} simulated=false blocked=${killswitchEngaged}`,
          tool_call: { tool: "halt_line", arguments: { reason: "high-severity porosity defect" } },
          tool_result: { 
            tool: "halt_line", 
            ok: !killswitchEngaged, 
            output: killswitchEngaged ? {} : { halted: true, line_id: "line-1" }, 
            simulated: false, 
            blocked: killswitchEngaged,
            error: killswitchEngaged ? "kill-switch engaged" : undefined
          },
          at: new Date().toISOString()
        })
      }
    } else {
      steps.push({
        kind: "act",
        summary: "notify_operator -> ok=true simulated=false blocked=false",
        tool_call: { tool: "notify_operator", arguments: { message: "Weld-QC pass. Line continues nominal rate." } },
        tool_result: { tool: "notify_operator", ok: true, output: { delivered: true }, simulated: false, blocked: false },
        at: new Date().toISOString()
      })
    }

    const activeModelObj = models.find(m => m.stage === "production")
    const activeModel = activeModelObj ? `${activeModelObj.name}:${activeModelObj.version}` : "weld-qc-detector:1"
    const newRun: AgentResult = {
      run_id: runId,
      tenant_id: tenantId,
      objective,
      steps,
      final: isAmbiguous ? "Escalated to operator override." : "Inspection cycle complete.",
      success: !killswitchEngaged && (!isDefect || !killswitchEngaged),
      needs_human: needsHuman,
      created_at: new Date().toISOString()
    }

    // Record audits
    const prevHash = auditEvents[auditEvents.length - 1]?.hash || "base"
    const nextHash = makeHash(runId + prevHash)
    const newAudit: AuditEvent = {
      seq: auditEvents.length + 1,
      tenant_id: tenantId,
      actor: "line-operator",
      action: "agent.invoke",
      resource: runId,
      detail: { objective, active_model: activeModel, needs_human: needsHuman },
      prev_hash: prevHash,
      hash: nextHash,
      at: new Date().toISOString()
    }

    set({
      agentRuns: [...agentRuns, newRun],
      auditEvents: [...auditEvents, newAudit],
      usageRecord: { ...usageRecord, agent_runs: usageRecord.agent_runs + 1 }
    })
    return newRun
  },

  toggleKillswitch: async (engage) => {
    const { mode, brainUrl, tenantId, auditEvents } = get()
    
    if (mode === "real") {
      try {
        await fetch(`${brainUrl}/killswitch`, {
          method: "POST",
          headers: jsonHeaders(tenantId, get().authToken),
          body: JSON.stringify({ tenant_id: tenantId, engage })
        })
      } catch (e) {
        console.error(e)
      }
    }

    const prevHash = auditEvents[auditEvents.length - 1]?.hash || "base"
    const nextHash = makeHash((engage ? "engage" : "release") + prevHash)
    const newAudit: AuditEvent = {
      seq: auditEvents.length + 1,
      tenant_id: tenantId,
      actor: "operator",
      action: engage ? "killswitch.engage" : "killswitch.release",
      resource: "killswitch",
      detail: {},
      prev_hash: prevHash,
      hash: nextHash,
      at: new Date().toISOString()
    }

    set({
      killswitchEngaged: engage,
      auditEvents: [...auditEvents, newAudit]
    })
  },

  addKnowledge: async (text, metadata) => {
    const { mode, brainUrl, tenantId, knowledgeItems } = get()
    const kid = `k-${Date.now()}`

    if (mode === "real") {
      try {
        await fetch(`${brainUrl}/knowledge`, {
          method: "POST",
          headers: jsonHeaders(tenantId, get().authToken),
          body: JSON.stringify({ tenant_id: tenantId, text, metadata })
        })
      } catch (e) {
        console.error(e)
      }
    }

    set({
      knowledgeItems: [...knowledgeItems, { id: kid, text, metadata }]
    })
  }
}))
