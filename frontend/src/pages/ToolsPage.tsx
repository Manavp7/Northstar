import React from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { ShieldCheck } from "lucide-react"

export const ToolsPage: React.FC = () => {
  const { killswitchEngaged } = useNorthstarStore()

  // Built-in schemas defined in our brain Tools registry
  const tools = [
    {
      name: "halt_line",
      description: "Instantly halt the conveyor belts and stop the weld production line.",
      parameters: {
        type: "object",
        properties: {
          reason: { type: "string", description: "Reason for line shutdown" }
        },
        required: ["reason"]
      },
      severity: "critical",
      safety: "ConfirmDialog backed"
    },
    {
      name: "flag_defect",
      description: "Flag weld visual anomalies and upload coordinate boundary boxes.",
      parameters: {
        type: "object",
        properties: {
          sample_uri: { type: "string", description: "S3 URI of defective weld frame" },
          severity: { type: "string", enum: ["low", "medium", "high"] }
        },
        required: ["sample_uri", "severity"]
      },
      severity: "medium",
      safety: "Guardrail sanitized"
    },
    {
      name: "notify_operator",
      description: "Dispatch slack or haptic alarms to line safety supervisors.",
      parameters: {
        type: "object",
        properties: {
          message: { type: "string" }
        },
        required: ["message"]
      },
      severity: "low",
      safety: "Always allowed"
    }
  ]

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      {/* Page Header */}
      <div>
        <h1 className="text-h1 font-mono tracking-tight text-text-primary">Tool & Connector Registry</h1>
        <p className="text-bodySm text-text-secondary font-sans">View valid tool schemas, execute sandboxed dry-runs, and configure safety thresholds.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {tools.map(tool => {
          const isHalt = tool.name === "halt_line"
          return (
            <div key={tool.name} className="bg-bg-surface border border-border-default rounded-sm p-5 flex flex-col justify-between gap-6">
              <div className="flex flex-col gap-2">
                <div className="flex items-center justify-between">
                  <span className="text-bodySm font-mono font-bold text-text-primary">{tool.name}</span>
                  <span className={`text-[10px] font-mono font-semibold border px-2 py-0.5 rounded-sm uppercase ${
                    tool.severity === "critical"
                      ? "bg-status-danger/10 text-status-danger border-status-danger/30"
                      : (tool.severity === "medium" ? "bg-status-warn/10 text-status-warn border-status-warn/30" : "bg-bg-surface2 text-text-muted border-border-subtle")
                  }`}>
                    {tool.severity}
                  </span>
                </div>
                <p className="text-caption font-sans text-text-secondary leading-relaxed">{tool.description}</p>
              </div>

              {/* Parameters rendered as a readable field list */}
              <div>
                <span className="text-[10px] font-mono text-text-muted uppercase">Parameters</span>
                <div className="mt-1.5 flex flex-col gap-2">
                  {Object.entries(tool.parameters.properties).map(([pname, raw]) => {
                    const def = raw as { type?: string; description?: string; enum?: string[] }
                    const required = (tool.parameters.required as string[] | undefined)?.includes(pname)
                    return (
                      <div key={pname} className="flex flex-col gap-0.5 border-l-2 border-border-subtle pl-2.5">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="font-mono text-bodySm text-text-primary">{pname}</span>
                          <span className="text-[10px] font-mono text-text-muted">
                            {def.enum ? def.enum.join(" | ") : def.type}
                          </span>
                          {required && <span className="text-[10px] font-mono text-accent uppercase">required</span>}
                        </div>
                        {def.description && (
                          <span className="text-caption font-sans text-text-secondary leading-snug">{def.description}</span>
                        )}
                      </div>
                    )
                  })}
                </div>
              </div>

              {/* Action Safety policy info */}
              <div className="flex items-center justify-between border-t border-border-subtle pt-3 text-caption font-mono text-text-secondary">
                <span>SAFETY:</span>
                <span className="text-text-primary">{isHalt && killswitchEngaged ? "BLOCKED BY KILLSWITCH" : tool.safety}</span>
              </div>
            </div>
          )
        })}
      </div>

      {/* General safety policy statement card */}
      <div className="p-5 bg-bg-surface border border-border-default rounded-sm flex items-start gap-4">
        <ShieldCheck className="w-8 h-8 text-status-success flex-shrink-0" />
        <div className="flex flex-col gap-1 font-sans">
          <div className="text-bodySm font-semibold text-text-primary">NeMo-Guardrails-style Strict Execution Invariant</div>
          <p className="text-caption text-text-secondary leading-relaxed">
            All tool actuations are passed through the input guardrails layer to scrub PII and filter out harmful prompt injections before being dispatched to physical actuators.
          </p>
        </div>
      </div>
    </div>
  )
}
