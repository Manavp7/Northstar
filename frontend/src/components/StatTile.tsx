import React from "react"
import { cn } from "../utils/cn"

interface StatTileProps {
  label: string
  value: string | number
  unit?: string
  delta?: {
    value: string | number
    direction: "up" | "down"
    type: "good" | "bad" | "neutral"
  }
  icon?: React.ReactNode
  className?: string
}

export const StatTile: React.FC<StatTileProps> = ({ label, value, unit, delta, icon, className }) => {
  return (
    <div className={cn("p-4 bg-bg-surface border border-border-default rounded-sm flex flex-col justify-between", className)}>
      <div className="flex items-center justify-between text-text-secondary">
        <span className="text-caption font-mono uppercase tracking-wide">{label}</span>
        {icon && <span className="text-text-muted">{icon}</span>}
      </div>
      
      <div className="mt-2 flex items-baseline gap-1">
        <span className="text-h1 font-mono font-semibold tracking-tight">{value}</span>
        {unit && <span className="text-caption text-text-secondary font-mono">{unit}</span>}
      </div>

      {delta && (
        <div className="mt-2 flex items-center gap-1.5 text-caption">
          <span
            className={cn(
              "font-mono font-medium",
              delta.type === "good" && "text-status-success",
              delta.type === "bad" && "text-status-danger",
              delta.type === "neutral" && "text-text-secondary"
            )}
          >
            {delta.direction === "up" ? "▲" : "▼"} {delta.value}
          </span>
          <span className="text-text-muted">vs previous</span>
        </div>
      )}
    </div>
  )
}
