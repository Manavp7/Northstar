/**
 * Northstar TypeScript SDK. Versioned with the platform (0.1.0).
 * Uses the global `fetch` (Node >= 18, browsers, edge runtimes).
 */

export const SDK_VERSION = "0.2.0";

export interface ClientOptions {
  /** Bearer JWT (required when AUTH_ENABLED=true). Mint via factory.devToken() or pass a real OIDC token. */
  token?: string;
  roles?: string;
  tenant?: string;
  subject?: string;
  timeoutMs?: number;
}

export class NorthstarError extends Error {
  constructor(public status: number, message: string) {
    super(`[${status}] ${message}`);
    this.name = "NorthstarError";
  }
}

class BaseClient {
  protected baseUrl: string;
  protected headers: Record<string, string>;
  protected timeoutMs: number;

  constructor(baseUrl: string, opts: ClientOptions = {}) {
    this.baseUrl = baseUrl.replace(/\/$/, "");
    this.timeoutMs = opts.timeoutMs ?? 60_000;
    this.headers = { "Content-Type": "application/json", "User-Agent": `northstar-sdk/${SDK_VERSION}` };
    if (opts.token) this.headers["Authorization"] = `Bearer ${opts.token}`;
    if (opts.roles) this.headers["X-Roles"] = opts.roles;
    if (opts.tenant) this.headers["X-Tenant-Id"] = opts.tenant;
    if (opts.subject) this.headers["X-Subject"] = opts.subject;
  }

  protected async req<T>(method: string, path: string, body?: unknown, query?: Record<string, unknown>): Promise<T> {
    const url = new URL(this.baseUrl + path);
    if (query) for (const [k, v] of Object.entries(query)) if (v !== undefined) url.searchParams.set(k, String(v));
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), this.timeoutMs);
    try {
      const resp = await fetch(url, {
        method,
        headers: this.headers,
        body: body !== undefined ? JSON.stringify(body) : undefined,
        signal: ctrl.signal,
      });
      if (!resp.ok) throw new NorthstarError(resp.status, await resp.text());
      const text = await resp.text();
      return (text ? JSON.parse(text) : undefined) as T;
    } finally {
      clearTimeout(t);
    }
  }

  health(): Promise<{ status: string; engine: string; mode: string }> {
    return this.req("GET", "/healthz");
  }
}

export interface Dataset { id: string; tenant_id: string; name: string; stats: Record<string, unknown>; }
export interface GenerationJob { id: string; status: string; progress: number; produced: number; rejected: number; output_dataset_id?: string; }
export interface AgentStep { kind: string; model?: string; summary: string; latency_ms: number; }
export interface AgentResult { run_id: string; objective: string; steps: AgentStep[]; final: string; success: boolean; needs_human: boolean; }
export interface Connector { connector_id: string; tenant_id: string; kind: string; category: string; uri: string; vertical: string; backend: string; state: string; }
export interface DistillReport { id: string; teacher_ref: string; student_ref: string; profile: string; teacher_recall: number; student_recall: number; retention: number; min_retention: number; latency_speedup: number; size_ratio: number; passed: boolean; reasons: string[]; }
export interface DevToken { access_token: string; token_type: string; expires_in: number; }

export class FactoryClient extends BaseClient {
  createSeedDataset(tenantId: string, name: string, samples: object[], vertical = "weld-qc"): Promise<Dataset> {
    return this.req("POST", "/datasets", { tenant_id: tenantId, name, samples, vertical });
  }
  listDatasets(tenantId: string): Promise<Dataset[]> {
    return this.req("GET", "/datasets", undefined, { tenant_id: tenantId });
  }
  submitJob(tenantId: string, seedDatasetId: string, opts: Partial<{ n_samples: number; quality: string; transfer_variations: string[]; edge_case_prompts: string[]; seed: number }> = {}): Promise<GenerationJob> {
    return this.req("POST", "/jobs", {
      tenant_id: tenantId, seed_dataset_id: seedDatasetId,
      n_samples: opts.n_samples ?? 1000, quality: opts.quality ?? "2b",
      transfer_variations: opts.transfer_variations ?? ["lighting", "weather", "wear"],
      edge_case_prompts: opts.edge_case_prompts ?? [], seed: opts.seed ?? 42,
    });
  }
  getJob(jobId: string): Promise<GenerationJob> { return this.req("GET", `/jobs/${jobId}`); }
  async waitForJob(jobId: string, pollMs = 500, timeoutMs = 120_000): Promise<GenerationJob> {
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
      const job = await this.getJob(jobId);
      if (job.status === "succeeded" || job.status === "failed") return job;
      await new Promise((r) => setTimeout(r, pollMs));
    }
    throw new NorthstarError(408, `job ${jobId} did not finish`);
  }
  async runGeneration(seedDatasetId: string, tenantId: string, nSamples = 1000): Promise<GenerationJob> {
    const job = await this.submitJob(tenantId, seedDatasetId, { n_samples: nSamples });
    return this.waitForJob(job.id);
  }
  getEval(reportId: string): Promise<Record<string, unknown>> { return this.req("GET", `/eval/${reportId}`); }
  listModels(tenantId: string): Promise<Array<Record<string, unknown>>> { return this.req("GET", "/models", undefined, { tenant_id: tenantId }); }
  promote(name: string, tenantId: string, version: number, stage = "production"): Promise<Record<string, unknown>> {
    return this.req("POST", `/models/${name}/promote`, { tenant_id: tenantId, version, stage });
  }
  usage(tenantId: string): Promise<Record<string, unknown>> { return this.req("GET", `/usage/${tenantId}`); }

  // data connectors (ingest)
  listConnectors(tenantId: string): Promise<Connector[]> { return this.req("GET", "/connectors", undefined, { tenant_id: tenantId }); }
  createConnector(tenantId: string, connectorId: string, kind: string, uri: string, vertical = "weld-qc"): Promise<Connector> {
    return this.req("POST", "/connectors", { tenant_id: tenantId, connector_id: connectorId, kind, uri, vertical });
  }
  ingestFromConnector(connectorId: string, tenantId: string, name: string, nFrames = 200, vertical = "weld-qc"): Promise<Dataset> {
    return this.req("POST", `/connectors/${connectorId}/ingest`, { tenant_id: tenantId, name, n_frames: nFrames, vertical });
  }
  readSignals(connectorId: string, tenantId: string): Promise<Record<string, unknown>> {
    return this.req("GET", `/connectors/${connectorId}/signals`, undefined, { tenant_id: tenantId });
  }

  // telemetry consent
  getConsent(tenantId: string): Promise<Record<string, unknown>> { return this.req("GET", `/telemetry/consent/${tenantId}`); }
  setConsent(tenantId: string, consented: boolean): Promise<Record<string, unknown>> {
    return this.req("POST", "/telemetry/consent", { tenant_id: tenantId, consented });
  }

  // distillation (Engine #3)
  distillProfiles(): Promise<Record<string, unknown>> { return this.req("GET", "/distill/profiles"); }
  runDistillation(tenantId: string, teacherRef: string, profile = "edge-small", calibrationDatasetId?: string): Promise<DistillReport> {
    return this.req("POST", "/distill", { tenant_id: tenantId, teacher_ref: teacherRef, profile, calibration_dataset_id: calibrationDatasetId ?? null });
  }
  listDistillations(tenantId: string): Promise<DistillReport[]> { return this.req("GET", "/distill", undefined, { tenant_id: tenantId }); }
  listStudents(tenantId: string): Promise<Array<Record<string, unknown>>> { return this.req("GET", "/students", undefined, { tenant_id: tenantId }); }

  // auth (dev tokens)
  devToken(subject = "demo-user", tenantId = "acme-weld", roles: string[] = ["admin"], ttlSeconds = 3600): Promise<DevToken> {
    return this.req("POST", "/auth/dev-token", { subject, tenant_id: tenantId, roles, ttl_seconds: ttlSeconds });
  }
}

export class BrainClient extends BaseClient {
  invoke(tenantId: string, objective: string, opts: Partial<{ media: string[]; audio: string; dry_run: boolean; allowed_tools: string[] }> = {}): Promise<AgentResult> {
    return this.req("POST", "/agent/invoke", {
      tenant_id: tenantId, objective, media_uris: opts.media ?? [],
      audio_uri: opts.audio ?? null, dry_run: opts.dry_run ?? false,
      allowed_tools: opts.allowed_tools ?? [],
    });
  }
  getRun(runId: string): Promise<AgentResult> { return this.req("GET", `/agent/runs/${runId}`); }
  listRuns(tenantId: string): Promise<AgentResult[]> { return this.req("GET", "/agent/runs", undefined, { tenant_id: tenantId }); }
  tools(): Promise<Array<Record<string, unknown>>> { return this.req("GET", "/tools"); }
  setKillswitch(tenantId: string, engage: boolean): Promise<{ engaged: boolean }> {
    return this.req("POST", "/killswitch", { tenant_id: tenantId, engage });
  }
  killswitchStatus(tenantId: string): Promise<{ engaged: boolean }> { return this.req("GET", `/killswitch/${tenantId}`); }
  addKnowledge(tenantId: string, text: string, metadata: object = {}): Promise<{ id: string }> {
    return this.req("POST", "/knowledge", { tenant_id: tenantId, text, metadata });
  }
  queryKnowledge(tenantId: string, q: string, k = 3): Promise<{ results: unknown[] }> {
    return this.req("GET", "/knowledge", undefined, { tenant_id: tenantId, q, k });
  }
  activeModel(tenantId: string, name = "weld-qc-detector", profile?: string): Promise<Record<string, unknown>> {
    return this.req("GET", "/models/active", undefined, { tenant_id: tenantId, name, profile });
  }
}

export class NorthstarClient {
  factory: FactoryClient;
  brain: BrainClient;
  constructor(
    factoryUrl = "http://localhost:8001",
    brainUrl = "http://localhost:8002",
    opts: ClientOptions = {},
  ) {
    this.factory = new FactoryClient(factoryUrl, opts);
    this.brain = new BrainClient(brainUrl, opts);
  }
}
