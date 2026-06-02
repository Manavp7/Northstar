import React, { useState } from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { Compass, Database, Sparkles, Award, Play, ArrowRight, CheckCircle2, RefreshCw } from "lucide-react"
import { StatusBadge } from "../components/StatusBadge"
import { AgentTraceTimeline } from "../components/AgentTraceTimeline"

export const SandboxPage: React.FC = () => {
  const { datasets, jobs, models, agentRuns, submitJob, promoteModel, invokeAgent } = useNorthstarStore()
  const [activeStep, setActiveStep] = useState<1 | 2 | 3 | 4>(1)
  const [isProcessing, setIsSearching] = useState(false)
  const [demoRunId, setDemoRunId] = useState<string | null>(null)

  const hasSeed = datasets.some(d => d.id === "ds-seed-1")
  const hasJob = jobs.length > 0
  const isProd = models.find(m => m.version === 2)?.stage === "production"

  const demoRun = agentRuns.find(r => r.run_id === demoRunId)

  // Step transitions
  const runStep1Ingest = () => {
    setActiveStep(2)
  }

  const runStep2Generate = async () => {
    setIsSearching(true)
    // Run synthetic generation job
    await submitJob("ds-seed-1", 1000, "2b")
    setIsSearching(false)
    setActiveStep(3)
  }

  const runStep3Promote = async () => {
    setIsSearching(true)
    await promoteModel("weld-qc-detector", 2, "production")
    setIsSearching(false)
    setActiveStep(4)
  }

  const runStep4Inspect = async (frameType: "defect" | "nominal") => {
    setIsSearching(true)
    const label = frameType === "defect" ? "mem://line/defect_clear_01.png" : "mem://line/nominal_02.png"
    const res = await invokeAgent(`inspect weld for defects using model v2`, [label])
    setDemoRunId(res.run_id)
    setIsSearching(false)
  }

  const resetSandbox = () => {
    // Just refresh view state
    setActiveStep(1)
    setDemoRunId(null)
  }

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      {/* Page Header */}
      <div className="flex items-center justify-between border-b border-border-default pb-4">
        <div>
          <h1 className="text-h1 font-mono tracking-tight text-text-primary flex items-center gap-2">
            <Compass className="w-6 h-6 text-status-warn" /> Weld-QC Golden-Path Sandbox
          </h1>
          <p className="text-bodySm text-text-secondary">Walk through the end-to-end lifecycle of the physical-AI closed loop in 4 guided steps.</p>
        </div>
        <button
          onClick={resetSandbox}
          className="px-3 py-1 bg-bg-surface3 hover:bg-bg-surface2 border border-border-default rounded-sm font-mono text-caption uppercase flex items-center gap-1 text-text-secondary hover:text-text-primary"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Reset Guide
        </button>
      </div>

      {/* Guided Progress Bar */}
      <div className="grid grid-cols-4 gap-4 font-mono text-caption text-text-secondary">
        {[
          { step: 1, label: "1. Curate Seed", desc: "Ingest baseline set", active: hasSeed },
          { step: 2, label: "2. Generate Synth", desc: "Cosmos 1000x scaling", active: hasJob },
          { step: 3, label: "3. Promote Model", desc: "Verify SBOM & Gating", active: isProd },
          { step: 4, label: "4. Edge Inspection", desc: "Nemotron inference loop", active: demoRunId !== null }
        ].map(s => {
          const isCurrent = activeStep === s.step
          return (
            <div
              key={s.step}
              onClick={() => setActiveStep(s.step as 1 | 2 | 3 | 4)}
              className={`p-3 border rounded-sm transition-all duration-200 cursor-pointer flex flex-col gap-1 ${
                isCurrent 
                  ? "border-accent bg-accent/5 text-text-primary" 
                  : (s.active ? "border-status-success/30 bg-status-success/5 text-status-success" : "border-border-default hover:bg-bg-surface2/30")
              }`}
            >
              <div className="font-bold">{s.label}</div>
              <div className="text-[10px] text-text-muted truncate">{s.desc}</div>
            </div>
          )
        })}
      </div>

      {/* Dynamic step view container */}
      <div className="bg-bg-surface border border-border-default rounded-sm p-6 flex flex-col gap-6 min-h-[400px]">
        {/* Step 1 View: Ingest */}
        {activeStep === 1 && (
          <div className="flex flex-col gap-4 animate-in fade-in duration-250">
            <div>
              <h2 className="text-h2 font-mono text-text-primary flex items-center gap-1.5">
                <Database className="w-5 h-5 text-accent" /> Curate Seed Real Dataset
              </h2>
              <p className="text-bodySm text-text-secondary mt-1 max-w-[800px]">
                In the real world, you start with a tiny amount of raw data (the cold-start problem). In this sandbox, we've loaded a weld-QC seed dataset containing 15 real weld frame grabs.
              </p>
            </div>

            <div className="p-4 bg-bg-base border border-border-subtle rounded-sm flex flex-col gap-3 font-mono text-caption text-text-secondary">
              <div className="flex justify-between text-text-primary font-bold">
                <span>WELD SEED curations:</span>
                <span className="text-status-success">LOADED</span>
              </div>
              <div>• DATASET: weld-QC-primary-seed (v1)</div>
              <div>• SAMPLES COUNT: 15 real samples</div>
              <div>• CLASS COUNT: 5 defect porosity, 10 nominal pass</div>
            </div>

            <button
              onClick={runStep1Ingest}
              className="self-start bg-accent hover:bg-accent-hover text-text-inverse px-5 py-2.5 rounded-sm font-mono text-bodySm font-bold flex items-center gap-2 transition-colors mt-2"
            >
              PROCEED TO COSMOS GENERATION <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* Step 2 View: Generate */}
        {activeStep === 2 && (
          <div className="flex flex-col gap-4 animate-in fade-in duration-250">
            <div>
              <h2 className="text-h2 font-mono text-text-primary flex items-center gap-1.5">
                <Sparkles className="w-5 h-5 text-purple-400" /> Cosmos World Simulation Generation
              </h2>
              <p className="text-bodySm text-text-secondary mt-1 max-w-[800px]">
                Scale your dataset 1000x with high-fidelity physical variations using Nvidia Cosmos Predict. Click generate to trigger a synthetic generation job.
              </p>
            </div>

            {isProcessing ? (
              <div className="p-12 text-center flex flex-col items-center justify-center gap-4 border border-border-subtle rounded-sm bg-bg-base">
                <RefreshCw className="w-8 h-8 text-accent animate-spin" />
                <div className="text-bodySm font-mono font-medium text-text-primary">Generating 1,000 synthetic weld defects in the background...</div>
                <div className="text-caption text-text-muted font-mono max-w-[400px]">Cosmos Predict is executing sim-to-real randomizations while Cosmo-Reason critics filter plausibility bounds.</div>
              </div>
            ) : hasJob ? (
              <div className="p-4 bg-status-success/10 border border-status-success/30 text-status-success rounded-sm flex items-center gap-3">
                <CheckCircle2 className="w-5 h-5 flex-shrink-0" />
                <div className="text-caption font-mono">
                  Synthetic generation complete! <span className="font-bold">v2 Augmented Dataset created</span> (1,000 synthetic samples + 15 real samples). Evaluation recall rose from 96.0% to 99.9%!
                </div>
              </div>
            ) : (
              <div className="p-4 bg-bg-base border border-border-subtle rounded-sm text-caption text-text-secondary font-mono flex flex-col gap-2">
                <div className="text-text-primary font-bold">PIPELINE CONFIGURATION:</div>
                <div>• GENERATOR: Cosmos-Predict 2b</div>
                <div>• SAMPLES TARGET: 1000 frames</div>
                <div>• CRITIQUE RATINGS: Auto-filtered via Cosmos-Reason-2 (threshold &gt;= 0.70)</div>
              </div>
            )}

            {!isProcessing && !hasJob && (
              <button
                onClick={runStep2Generate}
                className="self-start bg-accent hover:bg-accent-hover text-text-inverse px-5 py-2.5 rounded-sm font-mono text-bodySm font-bold flex items-center gap-2 transition-colors mt-2"
              >
                EXECUTE SYNTHETIC EXPANSION <ArrowRight className="w-4 h-4" />
              </button>
            )}

            {hasJob && !isProcessing && (
              <button
                onClick={() => setActiveStep(3)}
                className="self-start bg-accent hover:bg-accent-hover text-text-inverse px-5 py-2.5 rounded-sm font-mono text-bodySm font-bold flex items-center gap-2 transition-colors mt-2"
              >
                PROCEED TO MODEL PROMOTION <ArrowRight className="w-4 h-4" />
              </button>
            )}
          </div>
        )}

        {/* Step 3 View: Promote */}
        {activeStep === 3 && (
          <div className="flex flex-col gap-4 animate-in fade-in duration-250">
            <div>
              <h2 className="text-h2 font-mono text-text-primary flex items-center gap-1.5">
                <Award className="w-5 h-5 text-accent" /> Validate & Promote Candidate Model
              </h2>
              <p className="text-bodySm text-text-secondary mt-1 max-w-[800px]">
                The newly registered model v2 has been passed through our strict Readiness evaluation gates (Recall &gt;= 99.5%, FRR &lt;= 2.0%). Promote it to Active Live.
              </p>
            </div>

            {isProd ? (
              <div className="p-4 bg-status-success/10 border border-status-success/30 text-status-success rounded-sm flex items-center gap-3">
                <CheckCircle2 className="w-5 h-5 flex-shrink-0" />
                <div className="text-caption font-mono">
                  Model <span className="font-bold">weld-qc-detector:v2</span> has been promoted to production and hot-swapped into the Nemotron Brain runtime!
                </div>
              </div>
            ) : (
              <div className="p-4 bg-bg-base border border-border-subtle rounded-sm flex flex-col gap-3 font-mono text-caption text-text-secondary">
                <div className="flex justify-between text-text-primary font-bold">
                  <span>Candidate Evaluation card:</span>
                  <span className="text-status-success font-semibold">GATING PASSED</span>
                </div>
                <div>• RECALL: 99.9% (threshold &gt;= 99.5%)</div>
                <div>• FALSE REJECT RATE: 0.3% (threshold &lt;= 2.0%)</div>
                <div>• COSIGN SIGNATURE: COSIGN_HMAC_VERIFIED</div>
              </div>
            )}

            {!isProd && (
              <button
                onClick={runStep3Promote}
                className="self-start bg-accent hover:bg-accent-hover text-text-inverse px-5 py-2.5 rounded-sm font-mono text-bodySm font-bold flex items-center gap-2 transition-colors mt-2"
              >
                PROMOTE MODEL TO LIVE <ArrowRight className="w-4 h-4" />
              </button>
            )}

            {isProd && (
              <button
                onClick={() => setActiveStep(4)}
                className="self-start bg-accent hover:bg-accent-hover text-text-inverse px-5 py-2.5 rounded-sm font-mono text-bodySm font-bold flex items-center gap-2 transition-colors mt-2"
              >
                PROCEED TO EDGE INSPECTION <ArrowRight className="w-4 h-4" />
              </button>
            )}
          </div>
        )}

        {/* Step 4 View: Inspect Edge Perception */}
        {activeStep === 4 && (
          <div className="flex flex-col gap-6 animate-in fade-in duration-250">
            <div>
              <h2 className="text-h2 font-mono text-text-primary flex items-center gap-1.5">
                <Play className="w-5 h-5 text-status-success" /> Run Real-time Perception at the Edge
              </h2>
              <p className="text-bodySm text-text-secondary mt-1 max-w-[800px]">
                Simulate feed ingestion from physical sensors. Select a test frame to inspect, and view how Nemotron perceive-reason-plan loops actuate tools and handle safety kill-switches.
              </p>
            </div>

            {/* Ingestion triggers */}
            <div className="flex gap-4 font-mono text-caption">
              <button
                onClick={() => runStep4Inspect("nominal")}
                className="px-4 py-2 border border-border-default bg-bg-surface3 hover:bg-bg-surface2 rounded-sm font-semibold uppercase flex items-center gap-1.5"
              >
                <span>NOMINAL PASS WELD</span>
              </button>
              <button
                onClick={() => runStep4Inspect("defect")}
                className="px-4 py-2 border border-status-danger/30 bg-status-danger/10 hover:bg-status-danger/20 text-status-danger rounded-sm font-semibold uppercase flex items-center gap-1.5"
              >
                <span>POROSITY DEFECT WELD</span>
              </button>
            </div>

            {/* Display timeline if run */}
            {demoRun ? (
              <div className="border border-border-subtle p-5 rounded-sm bg-bg-base/30 flex flex-col gap-4">
                <div className="flex items-center justify-between border-b border-border-subtle pb-2 text-caption font-mono text-text-secondary">
                  <span>RUN ID: {demoRun.run_id}</span>
                  <StatusBadge type={demoRun.success ? "success" : "danger"} label={demoRun.success ? "NOMINAL" : "HALTED"} />
                </div>

                <AgentTraceTimeline steps={demoRun.steps} />

                <div className="p-3 bg-bg-surface2 border border-border-subtle rounded-sm font-mono text-caption text-text-secondary">
                  <span className="font-semibold text-text-primary uppercase">MOCK LOOP DEMO CONCLUSION:</span> {demoRun.final}
                </div>
              </div>
            ) : (
              <div className="p-8 border border-border-subtle border-dashed text-center rounded-sm font-mono text-caption text-text-muted italic">
                Select a weld frame above to invoke the active production model.
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
