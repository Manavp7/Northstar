import React from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { StatTile } from "../components/StatTile"
import { GaugeThreshold } from "../components/GaugeThreshold"
import { StatusBadge } from "../components/StatusBadge"
import {
  GitBranch, Loader, RotateCw, CheckCircle2, AlertTriangle, Eye, Sparkles, ShieldCheck, Rocket
} from "lucide-react"

const STATUS_BADGE: Record<string, { type: "success" | "warn" | "danger" | "info" | "neutral"; label: string }> = {
  monitoring: { type: "neutral", label: "monitoring" },
  queued: { type: "warn", label: "retrain queued" },
  retraining: { type: "info", label: "retraining" },
  deployed: { type: "success", label: "deployed" },
}

const LOOP_STAGES = [
  { icon: <Eye className="w-4 h-4" />, label: "Brain miss" },
  { icon: <AlertTriangle className="w-4 h-4" />, label: "Drift detect" },
  { icon: <Sparkles className="w-4 h-4" />, label: "Targeted gen" },
  { icon: <ShieldCheck className="w-4 h-4" />, label: "Eval gate" },
  { icon: <Rocket className="w-4 h-4" />, label: "Re-deploy" },
]

export const DriftPage: React.FC = () => {
  const { driftQueue, triggerRetraining } = useNorthstarStore()

  const breaching = driftQueue.filter(d => d.miss_rate > d.threshold && d.status !== "deployed").length
  const active = driftQueue.filter(d => d.status === "retraining" || d.status === "queued").length

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      <div className="border-b border-border-default pb-4">
        <h1 className="text-h1 font-mono tracking-tight text-text-primary">Drift & Retraining Queue</h1>
        <p className="text-bodySm text-text-secondary">
          The closed-loop seam. Runtime misses from the Brain are aggregated per model; when miss-rate breaches its
          threshold a targeted generation + eval-gated retrain is queued — no human babysitting required.
        </p>
      </div>

      {/* Closed-loop pipeline visual */}
      <div className="bg-bg-surface border border-border-default rounded-sm p-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          {LOOP_STAGES.map((s, i) => (
            <React.Fragment key={s.label}>
              <div className="flex items-center gap-2 font-mono text-bodySm text-text-secondary">
                <span className="w-7 h-7 rounded-sm bg-bg-surface2 border border-border-default flex items-center justify-center text-accent">
                  {s.icon}
                </span>
                <span>{s.label}</span>
              </div>
              {i < LOOP_STAGES.length - 1 && <span className="text-text-muted font-mono">→</span>}
            </React.Fragment>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <StatTile label="MODELS MONITORED" value={driftQueue.length} unit="active" icon={<GitBranch className="w-4 h-4" />} />
        <StatTile label="THRESHOLD BREACHES" value={breaching} unit="models" icon={<AlertTriangle className="w-4 h-4 text-status-warn" />} />
        <StatTile label="RETRAINS IN FLIGHT" value={active} unit="jobs" icon={<RotateCw className="w-4 h-4 text-status-info" />} />
      </div>

      <div className="flex flex-col gap-4">
        {driftQueue.map(item => {
          const badge = STATUS_BADGE[item.status]
          const canTrigger = item.status === "monitoring" || item.status === "queued"
          return (
            <div key={item.id} className="bg-bg-surface border border-border-default rounded-sm p-4">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-bodySm font-semibold text-data-synthetic">{item.model_ref}</span>
                  <span className="text-caption font-mono text-text-muted">{item.vertical}</span>
                  <StatusBadge type={badge.type} label={badge.label} />
                </div>
                <span className="text-caption font-mono text-text-muted">
                  updated {new Date(item.updated_at).toLocaleTimeString()}
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-stretch">
                <GaugeThreshold
                  label="Runtime miss-rate"
                  actual={item.miss_rate}
                  threshold={item.threshold}
                  operator="le"
                  formatType="percent"
                />
                <div className="p-4 bg-bg-surface2 border border-border-default rounded-sm flex flex-col justify-center gap-2 font-mono">
                  <div className="flex justify-between text-bodySm">
                    <span className="text-text-secondary">Window</span>
                    <span className="text-text-primary">{item.window} runs</span>
                  </div>
                  <div className="flex justify-between text-bodySm">
                    <span className="text-text-secondary">Misses</span>
                    <span className="text-text-primary">{item.misses}</span>
                  </div>
                  <div className="flex justify-between text-bodySm">
                    <span className="text-text-secondary">Avg confidence</span>
                    <span className="text-text-primary">{(item.avg_confidence * 100).toFixed(0)}%</span>
                  </div>
                </div>
                <div className="flex flex-col justify-center items-center gap-3 p-4 bg-bg-surface2 border border-border-default rounded-sm">
                  {item.status === "retraining" ? (
                    <div className="flex flex-col items-center gap-2 text-status-info font-mono text-bodySm">
                      <Loader className="w-6 h-6 animate-spin" />
                      <span>retraining + re-gating…</span>
                    </div>
                  ) : item.status === "deployed" ? (
                    <div className="flex flex-col items-center gap-2 text-status-success font-mono text-bodySm text-center">
                      <CheckCircle2 className="w-6 h-6" />
                      <span>retrained model re-gated & deployed</span>
                    </div>
                  ) : (
                    <button
                      onClick={() => triggerRetraining(item.id)}
                      disabled={!canTrigger}
                      className="bg-accent hover:bg-accent-hover text-text-inverse px-4 py-2 rounded-sm font-mono text-bodySm font-bold flex items-center gap-2 transition-colors disabled:opacity-50"
                    >
                      <RotateCw className="w-4 h-4" /> TRIGGER RETRAIN
                    </button>
                  )}
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
