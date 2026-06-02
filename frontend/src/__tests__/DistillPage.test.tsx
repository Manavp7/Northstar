import { describe, it, expect, beforeEach } from "vitest"
import { render, screen } from "@testing-library/react"
import { DistillPage } from "../pages/DistillPage"
import { useNorthstarStore, type ModelArtifact } from "../store/useNorthstarStore"

const teacher: ModelArtifact = {
  name: "weld-qc-detector", version: 1, tenant_id: "acme-weld", vertical: "weld-qc",
  stage: "production", nim_uri: "nim://acme-weld/weld-qc-detector:v1",
  trained_on_dataset_id: "ds-1", eval_report_id: "rep-1",
  card: { intended_use: "qc", training_data: "", eval_summary: "", readiness_passed: true, synthetic_to_real_ratio: "", limitations: "", licenses: [] },
  created_at: new Date().toISOString(),
}

describe("DistillPage", () => {
  beforeEach(() => {
    useNorthstarStore.setState({ mode: "mock", models: [teacher], students: [], distillReports: [] })
  })

  it("renders the Engine #3 header and the empty state", () => {
    render(<DistillPage />)
    expect(screen.getByText(/Distillation Factory/i)).toBeInTheDocument()
    expect(screen.getByText(/\(Engine #3\)/i)).toBeInTheDocument()
    expect(screen.getByText(/No distillation runs yet/i)).toBeInTheDocument()
  })

  it("lists the gated teacher as a distillation source", () => {
    render(<DistillPage />)
    // the teacher appears in the <select> of candidate teachers
    expect(screen.getByText(/weld-qc-detector:1/)).toBeInTheDocument()
  })
})
