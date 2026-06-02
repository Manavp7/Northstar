import React, { useState } from "react"
import { cn } from "../utils/cn"
import { Eye, Brain, Clipboard, Wrench, Play, ShieldAlert, CheckCircle, AlertTriangle } from "lucide-react"
import { KeyValueView } from "./KeyValueView"

export interface AgentStepData {
  kind: "perceive" | "reason" | "plan" | "tool" | "act"
  summary: string
  model?: string
  latency_ms?: number
  confidence?: number
  at?: string
  tool_call?: {
    tool: string
    arguments: Record<string, unknown>
    dry_run?: boolean
  }
  tool_result?: {
    tool: string
    ok: boolean
    output: Record<string, unknown>
    error?: string
    simulated?: boolean
    blocked?: boolean
  }
}

interface AgentTraceTimelineProps {
  steps: AgentStepData[]
  className?: string
}

const iconMap = {
  perceive: <Eye className="w-4 h-4 text-status-info" />,
  reason: <Brain className="w-4 h-4 text-data-synthetic" />,
  plan: <Clipboard className="w-4 h-4 text-status-warn" />,
  tool: <Wrench className="w-4 h-4 text-text-secondary" />,
  act: <Play className="w-4 h-4 text-status-success" />,
}

const bgMap = {
  perceive: "border-status-info/30 bg-status-info/5",
  reason: "border-purple-500/30 bg-purple-500/5",
  plan: "border-status-warn/30 bg-status-warn/5",
  tool: "border-border-default bg-bg-surface2/50",
  act: "border-status-success/30 bg-status-success/5",
}

export const AgentTraceTimeline: React.FC<AgentTraceTimelineProps> = ({ steps, className }) => {
  const [expandedStep, setExpandedStep] = useState<number | null>(null)

  return (
    <div className={cn("relative flex flex-col gap-6 pl-6 border-l border-border-subtle", className)}>
      {steps.map((step, idx) => {
        const isExpanded = expandedStep === idx
        const isLowConf = step.confidence !== undefined && step.confidence < 0.6
        const isAct = step.kind === "act"
        const isBlocked = step.tool_result?.blocked
        const isSimulated = step.tool_result?.simulated
        const hasDetails = !!(step.tool_call || step.tool_result)

        return (
          <div key={idx} className="relative flex flex-col group">
            {/* Timeline dot */}
            <div className={cn(
              "absolute -left-[35px] top-1 w-6 h-6 rounded-sm border flex items-center justify-center bg-bg-base z-10 transition-colors duration-200",
              isBlocked ? "border-status-danger text-status-danger" : "border-border-strong text-text-primary"
            )}>
              {isBlocked ? <ShieldAlert className="w-3.5 h-3.5 animate-pulse" /> : iconMap[step.kind]}
            </div>

            {/* Main step container */}
            <div className={cn(
              "p-4 border rounded-sm transition-all duration-200",
              bgMap[step.kind],
              isBlocked && "border-status-danger/30 bg-status-danger/5",
              isExpanded && "ring-1 ring-accent"
            )}>
              <div className="flex items-start justify-between gap-4">
                <div className="flex flex-col gap-1">
                  <div className="flex items-center gap-2">
                    <span className="text-caption font-mono uppercase tracking-wide font-semibold text-text-primary">
                      {step.kind}
                    </span>
                    {step.model && (
                      <span className="text-caption font-mono text-text-secondary bg-bg-surface3 border border-border-subtle px-1 rounded-sm">
                        {step.model}
                      </span>
                    )}
                    {step.latency_ms !== undefined && (
                      <span className="text-caption font-mono text-text-muted">
                        {step.latency_ms.toFixed(0)}ms
                      </span>
                    )}
                  </div>
                  <h4 className="text-bodySm font-mono font-medium text-text-primary">{step.summary}</h4>
                </div>

                <div className="flex items-center gap-2">
                  {step.confidence !== undefined && (
                    <div className="text-right">
                      <div className="text-caption text-text-muted font-mono">CONFIDENCE</div>
                      <div className={cn(
                        "text-bodySm font-mono font-bold",
                        isLowConf ? "text-status-warn" : "text-status-success"
                      )}>
                        {(step.confidence * 100).toFixed(0)}%
                      </div>
                    </div>
                  )}
                  {hasDetails && (
                    <button
                      onClick={() => setExpandedStep(isExpanded ? null : idx)}
                      className="px-2 py-1 border border-border-default bg-bg-surface3 hover:bg-bg-surface rounded-sm text-caption font-mono text-text-secondary transition-colors"
                    >
                      {isExpanded ? "HIDE" : "DETAILS"}
                    </button>
                  )}
                </div>
              </div>

              {/* Status and simulated flags for actions */}
              {isAct && step.tool_result && (
                <div className="mt-3 flex items-center gap-3 border-t border-border-subtle pt-2">
                  <div className="flex items-center gap-1.5 text-caption font-mono">
                    <span className="text-text-muted">STATUS:</span>
                    {step.tool_result.ok ? (
                      <span className="text-status-success flex items-center gap-1">
                        <CheckCircle className="w-3 h-3" /> OK
                      </span>
                    ) : (
                      <span className="text-status-danger flex items-center gap-1">
                        <AlertTriangle className="w-3 h-3" /> FAILED
                      </span>
                    )}
                  </div>
                  {isSimulated && (
                    <span className="text-caption font-mono text-status-warn bg-status-warnBg/10 border border-status-warn/20 px-1.5 py-0.5 rounded-sm">
                      SIMULATED ACTION
                    </span>
                  )}
                  {isBlocked && (
                    <span className="text-caption font-mono text-status-danger bg-status-dangerBg/10 border border-status-danger/20 px-1.5 py-0.5 rounded-sm animate-pulse">
                      KILL-SWITCH BLOCKED
                    </span>
                  )}
                </div>
              )}

              {/* Collapsible drawer content */}
              {isExpanded && hasDetails && (
                <div className="mt-4 border-t border-border-default pt-3 flex flex-col gap-3 font-mono text-caption text-text-secondary">
                  {step.tool_call && (
                    <div>
                      <div className="font-semibold text-text-primary mb-1.5">TOOL CALL</div>
                      <div className="p-3 bg-bg-base border border-border-subtle rounded-sm">
                        <KeyValueView data={step.tool_call} />
                      </div>
                    </div>
                  )}
                  {step.tool_result && (
                    <div>
                      <div className="font-semibold text-text-primary mb-1.5">TOOL RESULT</div>
                      <div className="p-3 bg-bg-base border border-border-subtle rounded-sm">
                        <KeyValueView data={step.tool_result} />
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        )
      })}
    </div>
  )
}
