import React from "react"
import { cn } from "../utils/cn"

interface GaugeThresholdProps {
  label: string
  actual: number
  threshold: number
  operator: "ge" | "le"
  formatType: "percent" | "number"
  className?: string
}

export const GaugeThreshold: React.FC<GaugeThresholdProps> = ({
  label,
  actual,
  threshold,
  operator,
  formatType,
  className,
}) => {
  const isPass = operator === "ge" ? actual >= threshold : actual <= threshold
  
  const formatValue = (v: number) => {
    if (formatType === "percent") {
      return `${(v * 100).toFixed(1)}%`
    }
    return v.toFixed(3)
  }

  // Calculate percentage fill for the track
  const progressPercent = Math.min(100, Math.max(0, formatType === "percent" ? actual * 100 : (actual / (threshold || 1)) * 50))

  return (
    <div className={cn("p-4 bg-bg-surface border border-border-default rounded-sm flex flex-col justify-between", className)}>
      <div className="flex items-center justify-between">
        <span className="text-bodySm font-medium">{label}</span>
        <span
          className={cn(
            "text-caption font-mono uppercase tracking-wide border px-1.5 py-0.5 rounded-sm",
            isPass ? "bg-status-success/10 text-status-success border-status-success/20" : "bg-status-danger/10 text-status-danger border-status-danger/20"
          )}
        >
          {isPass ? "PASS" : "FAIL"}
        </span>
      </div>

      <div className="mt-4 flex items-baseline justify-between">
        <div>
          <div className="text-caption text-text-secondary font-mono">ACTUAL</div>
          <div className="text-h2 font-mono font-semibold">{formatValue(actual)}</div>
        </div>
        <div className="text-right">
          <div className="text-caption text-text-secondary font-mono">GATED</div>
          <div className="text-bodySm font-mono text-text-secondary">
            {operator === "ge" ? "≥" : "≤"} {formatValue(threshold)}
          </div>
        </div>
      </div>

      <div className="mt-4 w-full h-1.5 bg-bg-base border border-border-subtle rounded-pill overflow-hidden">
        <div
          className={cn("h-full transition-all duration-300", isPass ? "bg-status-success" : "bg-status-danger")}
          style={{ width: `${progressPercent}%` }}
        />
      </div>
    </div>
  )
}
