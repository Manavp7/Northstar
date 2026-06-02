import { describe, it, expect, beforeEach } from "vitest"
import { useNorthstarStore, type ModelArtifact, type EvalReport } from "../store/useNorthstarStore"

const teacher: ModelArtifact = {
  name: "weld-qc-detector",
  version: 1,
  tenant_id: "acme-weld",
  vertical: "weld-qc",
  stage: "production",
  nim_uri: "nim://acme-weld/weld-qc-detector:v1",
  trained_on_dataset_id: "ds-1",
  eval_report_id: "rep-1",
  card: {
    intended_use: "qc", training_data: "", eval_summary: "", readiness_passed: true,
    synthetic_to_real_ratio: "", limitations: "", licenses: [],
  },
  created_at: new Date().toISOString(),
}

const report: EvalReport = {
  id: "rep-1", tenant_id: "acme-weld", model_ref: "weld-qc-detector:1", dataset_id: "ds-1",
  recall: 0.96, precision: 0.94, false_reject_rate: 0.035, fid: 0, kid: 0,
  real_only_accuracy: 0.88, augmented_accuracy: 0.88,
  thresholds: { min_recall: 0.95, max_false_reject_rate: 0.05, min_synthetic_uplift: 0, max_fid: 50 },
  gate: { passed: true, reasons: [] },
}

const baseAudit = {
  seq: 1, tenant_id: "acme-weld", actor: "system", action: "seed", resource: "x",
  detail: {}, prev_hash: "", hash: "abc123", at: new Date().toISOString(),
}

describe("useNorthstarStore (mock mode)", () => {
  beforeEach(() => {
    useNorthstarStore.setState({
      mode: "mock",
      tenantId: "acme-weld",
      authToken: null,
      models: [teacher],
      students: [],
      distillReports: [],
      evalReports: { "rep-1": report },
      datasets: [],
      auditEvents: [baseAudit],
      connectors: [
        { connector_id: "cam-01", tenant_id: "acme-weld", kind: "rtsp", category: "frame", uri: "rtsp://x", vertical: "weld-qc", backend: "mock", state: "connected" },
      ],
      consent: { telemetry_enabled: true, consented: true, export_allowed: true },
    })
  })

  describe("runDistillation", () => {
    it("produces a retention-gated student and registers it", async () => {
      const rep = await useNorthstarStore.getState().runDistillation("weld-qc-detector:1", "edge-small")
      expect(rep.profile).toBe("edge-small")
      expect(rep.passed).toBe(true)
      expect(rep.retention).toBeGreaterThanOrEqual(rep.min_retention)
      expect(rep.student_recall).toBeLessThanOrEqual(rep.teacher_recall)
      expect(rep.latency_speedup).toBeGreaterThan(1)

      const state = useNorthstarStore.getState()
      expect(state.distillReports).toHaveLength(1)
      expect(state.students.some(s => s.name === "weld-qc-detector-edge-small")).toBe(true)
      // a distill audit event is chained on
      expect(state.auditEvents.at(-1)?.action).toBe("distill.register")
    })

    it("is deterministic for the same teacher + profile", async () => {
      const a = await useNorthstarStore.getState().runDistillation("weld-qc-detector:1", "edge-nano")
      const b = await useNorthstarStore.getState().runDistillation("weld-qc-detector:1", "edge-nano")
      expect(a.retention).toBe(b.retention)
      expect(a.latency_speedup).toBe(b.latency_speedup)
    })
  })

  describe("ingestFromConnector", () => {
    it("curates frames into a seed dataset with ~30% defects", async () => {
      const ds = await useNorthstarStore.getState().ingestFromConnector("cam-01", "ingest-test", 100)
      expect(ds.stats.n_real).toBe(100)
      expect(ds.stats.class_counts.defect).toBeGreaterThan(0)
      expect(ds.stats.class_counts.defect + ds.stats.class_counts.nominal).toBe(100)
      const state = useNorthstarStore.getState()
      expect(state.datasets.some(d => d.id === ds.id)).toBe(true)
      expect(state.auditEvents.at(-1)?.action).toBe("connector.ingest")
    })
  })

  describe("setConsent", () => {
    it("opting out blocks telemetry export", async () => {
      await useNorthstarStore.getState().setConsent(false)
      const c = useNorthstarStore.getState().consent
      expect(c.consented).toBe(false)
      expect(c.export_allowed).toBe(false)
      expect(useNorthstarStore.getState().auditEvents.at(-1)?.action).toBe("telemetry.consent")
    })
  })
})
