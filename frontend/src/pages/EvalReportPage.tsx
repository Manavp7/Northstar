import React from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { GaugeThreshold } from "../components/GaugeThreshold"
import { BarCompare } from "../components/BarCompare"
import { Award, AlertTriangle, ShieldCheck } from "lucide-react"

export const EvalReportPage: React.FC = () => {
  const { evalReports, models } = useNorthstarStore()

  // Get the most recent report or mock default
  const reports = Object.values(evalReports)
  const activeReport = reports[reports.length - 1]

  const lastModel = models[models.length - 1]
  const activeModelRef = lastModel ? `${lastModel.name}:${lastModel.version}` : "weld-qc-detector:candidate"

  if (!activeReport) {
    return (
      <div className="p-12 text-center border border-border-default rounded-sm flex flex-col items-center justify-center gap-2">
        <Award className="w-8 h-8 text-text-muted animate-pulse" />
        <div className="text-bodySm font-medium">No evaluation reports generated yet.</div>
        <p className="text-caption text-text-secondary">Run a pipeline generation job first to produce a model validation card.</p>
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      {/* Page Header */}
      <div className="flex items-center justify-between border-b border-border-default pb-4">
        <div>
          <h1 className="text-h1 font-mono tracking-tight text-text-primary">Evaluation & Readiness Gate</h1>
          <p className="text-bodySm text-text-secondary">Measured on a completely held-out REAL test dataset before/after synthetic augmentation.</p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-caption text-text-secondary font-mono">GATE RESULT:</span>
          <span className={`text-bodySm font-mono font-bold border px-3 py-1.5 rounded-sm uppercase ${
            activeReport.gate.passed 
              ? "bg-status-success/10 text-status-success border-status-success/30" 
              : "bg-status-danger/10 text-status-danger border-status-danger/30"
          }`}>
            {activeReport.gate.passed ? "GATE PASSED: READY" : "GATE BLOCKED: CRITICAL"}
          </span>
        </div>
      </div>

      {/* Grid of numeric metrics gauges */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <GaugeThreshold
          label="Model Recall (Headline)"
          actual={activeReport.recall}
          threshold={activeReport.thresholds.min_recall}
          operator="ge"
          formatType="percent"
        />
        <GaugeThreshold
          label="False Reject Rate (FRR)"
          actual={activeReport.false_reject_rate}
          threshold={activeReport.thresholds.max_false_reject_rate}
          operator="le"
          formatType="percent"
        />
        <GaugeThreshold
          label="Fréchet Inception Dist (FID)"
          actual={activeReport.fid}
          threshold={activeReport.thresholds.max_fid}
          operator="le"
          formatType="number"
        />
        <div className="p-4 bg-bg-surface border border-border-default rounded-sm flex flex-col justify-between">
          <div>
            <span className="text-caption font-mono uppercase tracking-wide text-text-secondary">VAL DATASET</span>
            <div className="text-bodySm font-mono font-bold mt-1 text-text-primary">weld-qc-heldout-real</div>
          </div>
          <div>
            <span className="text-caption font-mono uppercase tracking-wide text-text-secondary">CANDIDATE VERSION</span>
            <div className="text-bodySm font-mono font-bold text-accent">{activeModelRef}</div>
          </div>
        </div>
      </div>

      {/* Visual compare bars */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 p-6 bg-bg-surface border border-border-default rounded-sm">
          <BarCompare
            realOnly={activeReport.real_only_accuracy}
            augmented={activeReport.augmented_accuracy}
            title="Accuracy Performance Comparison"
          />
        </div>

        {/* Sidebar explaining evaluation invariants */}
        <div className="lg:col-span-1 p-6 bg-bg-surface border border-border-default rounded-sm flex flex-col gap-4">
          <h3 className="text-caption font-mono uppercase tracking-wide text-text-primary flex items-center gap-1.5 border-b border-border-default pb-2">
            <ShieldCheck className="w-4 h-4 text-status-success" /> Gating Invariants
          </h3>
          <p className="text-bodySm text-text-secondary font-sans leading-relaxed">
            The platform registry strictly enforces these threshold checks. A model is blocked from registering to staging or production if even a single metric slips below minimum quality gates.
          </p>
          <div className="flex flex-col gap-2 font-mono text-caption text-text-secondary">
            <div className="flex items-center justify-between border-b border-border-subtle py-1">
              <span>Min Recall:</span>
              <span className="text-text-primary">&gt;= 99.5%</span>
            </div>
            <div className="flex items-center justify-between border-b border-border-subtle py-1">
              <span>Max FRR:</span>
              <span className="text-text-primary">&lt;= 2.0%</span>
            </div>
            <div className="flex items-center justify-between border-b border-border-subtle py-1">
              <span>FID Ceiling:</span>
              <span className="text-text-primary">&lt; 50.0</span>
            </div>
          </div>
          {!activeReport.gate.passed && (
            <div className="p-3 bg-status-danger/10 border border-status-danger/20 text-status-danger rounded-sm text-caption font-mono flex items-start gap-1.5">
              <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <span>Gate blocked due to failing reasons: {activeReport.gate.reasons.join(", ")}</span>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
