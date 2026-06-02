import React, { useState } from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { Play, ClipboardList, Send, Loader, UserCheck, Cpu } from "lucide-react"
import { AgentTraceTimeline } from "../components/AgentTraceTimeline"
import { StatusBadge } from "../components/StatusBadge"

export const AgentTracePage: React.FC = () => {
  const { agentRuns, invokeAgent, models } = useNorthstarStore()
  const [objective, setObjective] = useState("inspect weld for defects")
  const [selectedFrame, setSelectedFrame] = useState("mem://line/defect_clear_01.png")
  const [isInvoking, setIsInvoking] = useState(false)
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null)

  const activeRun = agentRuns.find(r => r.run_id === (selectedRunId || agentRuns[0]?.run_id))
  const prodModelObj = models.find(m => m.stage === "production")
  const prodModel = prodModelObj ? `${prodModelObj.name}:v${prodModelObj.version}` : "weld-qc-detector:1"

  const frames = [
    { label: "Nominal Pass Frame", value: "mem://line/nominal_02.png" },
    { label: "Clear Porosity Defect", value: "mem://line/defect_clear_01.png" },
    { label: "Ambiguous Crater Shadow", value: "mem://line/ambiguous_defect_03.png" },
  ]

  const handleInvoke = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!objective.trim()) return

    setIsInvoking(true)
    const res = await invokeAgent(objective, [selectedFrame])
    setIsInvoking(false)
    setSelectedRunId(res.run_id)
  }

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      {/* Page Header */}
      <div>
        <h1 className="text-h1 font-mono tracking-tight text-text-primary">Agent Trace Logs</h1>
        <p className="text-bodySm text-text-secondary">Inspect perceive → reason → plan → act timelines. Low confidence cycles trigger human review and feedback loops.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left panel: Trigger custom agent invoke */}
        <div className="lg:col-span-1 flex flex-col gap-6">
          <div className="bg-bg-surface border border-border-default rounded-sm p-5 flex flex-col gap-4">
            <h3 className="text-caption font-mono uppercase tracking-wide text-text-secondary border-b border-border-default pb-2 flex items-center gap-1.5">
              <Play className="w-4 h-4 text-status-success" /> Invoke Multimodal Agent
            </h3>

            <form onSubmit={handleInvoke} className="flex flex-col gap-4 font-mono text-bodySm">
              <div className="flex flex-col gap-1.5">
                <label className="text-caption text-text-secondary uppercase">OBJECTIVE / PROMPT:</label>
                <textarea
                  value={objective}
                  onChange={e => setObjective(e.target.value)}
                  rows={2}
                  className="bg-bg-base border border-border-default text-text-primary px-3 py-2 rounded-sm focus:border-accent outline-none font-mono"
                  required
                />
              </div>

              <div className="flex flex-col gap-1.5">
                <label className="text-caption text-text-secondary uppercase">WELD FRAME (MEDIA INGESTION):</label>
                <div className="flex flex-col gap-2">
                  {frames.map(f => (
                    <button
                      key={f.value}
                      type="button"
                      onClick={() => setSelectedFrame(f.value)}
                      className={`px-3 py-2 text-left border rounded-sm transition-colors text-caption uppercase flex items-center justify-between ${
                        selectedFrame === f.value 
                          ? "bg-accent/10 border-accent text-accent font-semibold" 
                          : "border-border-default hover:bg-bg-surface2 text-text-secondary"
                      }`}
                    >
                      <span>{f.label}</span>
                      <span className="text-[10px] text-text-muted">{f.value.split("/").pop()}</span>
                    </button>
                  ))}
                </div>
              </div>

              <div className="p-3 bg-bg-base border border-border-subtle rounded-sm text-caption text-text-secondary">
                <div className="font-semibold text-text-primary mb-1 uppercase">Active Model:</div>
                <div className="flex items-center gap-2">
                  <Cpu className="w-4 h-4 text-data-real" />
                  <span>{prodModel} (Production)</span>
                </div>
              </div>

              <button
                type="submit"
                disabled={isInvoking}
                className="w-full bg-accent hover:bg-accent-hover text-text-inverse py-2 rounded-sm font-semibold uppercase text-caption flex items-center justify-center gap-1.5 transition-colors"
              >
                {isInvoking ? <Loader className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                RUN AGENT CYCLE
              </button>
            </form>
          </div>

          {/* List of past runs */}
          <div className="bg-bg-surface border border-border-default rounded-sm overflow-hidden flex flex-col">
            <div className="px-4 py-3 bg-bg-surface2 border-b border-border-default flex items-center gap-2">
              <ClipboardList className="w-4 h-4 text-accent" />
              <span className="text-caption font-mono uppercase font-bold text-text-primary">Recent Agent Runs</span>
            </div>

            <div className="divide-y divide-border-subtle max-h-[300px] overflow-y-auto">
              {agentRuns.map(run => {
                const isSelected = run.run_id === (selectedRunId || agentRuns[0]?.run_id)
                return (
                  <button
                    key={run.run_id}
                    onClick={() => setSelectedRunId(run.run_id)}
                    className={`w-full text-left p-3 hover:bg-bg-surface2/30 transition-colors flex flex-col gap-1 ${
                      isSelected ? "bg-bg-surface2/40 border-l-2 border-accent pl-[10px]" : "border-l-2 border-transparent"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-caption font-mono font-bold text-text-primary">{run.run_id}</span>
                      <StatusBadge type={run.needs_human ? "warn" : (run.success ? "success" : "danger")} label={run.needs_human ? "needs_human" : (run.success ? "success" : "halted")} />
                    </div>
                    <div className="text-caption font-mono text-text-muted truncate max-w-[200px]">{run.objective}</div>
                  </button>
                )
              })}
            </div>
          </div>
        </div>

        {/* Right panel: Step timeline viewer */}
        <div className="lg:col-span-2 flex flex-col gap-4">
          {activeRun ? (
            <div className="bg-bg-surface border border-border-default rounded-sm p-6 flex flex-col gap-6">
              {/* Header metrics */}
              <div className="flex items-start justify-between border-b border-border-default pb-4">
                <div>
                  <h2 className="text-h2 font-mono text-text-primary">Run Trace: {activeRun.run_id}</h2>
                  <div className="flex items-center gap-4 text-caption font-mono text-text-secondary mt-1">
                    <span>OBJECTIVE: "{activeRun.objective}"</span>
                    <span>•</span>
                    <span>TENANT: {activeRun.tenant_id.toUpperCase()}</span>
                  </div>
                </div>
              </div>

              {/* Warnings and Escalate banners */}
              {activeRun.needs_human && (
                <div className="p-4 bg-status-warn/10 border border-status-warn/20 text-status-warn rounded-sm flex items-start gap-3">
                  <UserCheck className="w-5 h-5 flex-shrink-0 animate-pulse mt-0.5" />
                  <div>
                    <div className="text-bodySm font-mono font-bold uppercase">Human Review Requested (HIL)</div>
                    <div className="text-caption font-sans leading-relaxed mt-0.5">
                      Low confidence or safety anomaly detected. All physical action requests have been demoted to mock simulation. Privacy-safe failure metadata has been queued back to the Cosmos Factory feedback stream.
                    </div>
                  </div>
                </div>
              )}

              {/* Render the vertical timeline component */}
              <AgentTraceTimeline steps={activeRun.steps} />

              <div className="p-4 bg-bg-base border border-border-subtle rounded-sm font-mono text-caption text-text-secondary">
                <span className="font-semibold text-text-primary">FINAL CONCLUSION:</span> {activeRun.final}
              </div>
            </div>
          ) : (
            <div className="p-12 text-center border border-border-default rounded-sm flex flex-col items-center justify-center gap-2">
              <Loader className="w-8 h-8 text-text-muted animate-spin" />
              <div className="text-bodySm font-medium">Trace logs loading...</div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
