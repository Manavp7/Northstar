import React from "react"

interface BarCompareProps {
  realOnly: number
  augmented: number
  title: string
  className?: string
}

export const BarCompare: React.FC<BarCompareProps> = ({ realOnly, augmented, title, className }) => {
  const uplift = augmented - realOnly
  const realPct = (realOnly * 100).toFixed(1)
  const augPct = (augmented * 100).toFixed(1)
  const upliftPct = (uplift * 100).toFixed(1)

  return (
    <div className={className}>
      <h3 className="text-caption font-mono uppercase tracking-wide text-text-secondary mb-3">{title}</h3>
      <div className="flex flex-col gap-4">
        {/* Real-Only Bar */}
        <div>
          <div className="flex items-center justify-between text-caption font-mono text-text-secondary mb-1">
            <span>REAL-ONLY MODEL (BASELINE)</span>
            <span className="font-semibold text-text-primary">{realPct}%</span>
          </div>
          <div className="w-full h-4 bg-bg-base border border-border-default rounded-sm overflow-hidden flex">
            <div className="bg-data-real h-full" style={{ width: `${realOnly * 100}%` }} />
          </div>
        </div>

        {/* Augmented Bar */}
        <div>
          <div className="flex items-center justify-between text-caption font-mono text-text-secondary mb-1">
            <span>SYNTHETIC-AUGMENTED MODEL</span>
            <span className="font-semibold text-status-success">{augPct}%</span>
          </div>
          <div className="w-full h-4 bg-bg-base border border-border-default rounded-sm overflow-hidden flex">
            <div className="bg-data-uplift h-full" style={{ width: `${augmented * 100}%` }} />
          </div>
        </div>

        {/* Metric uplift summary */}
        <div className="p-3 bg-bg-surface2 border border-border-subtle rounded-sm flex items-center justify-between">
          <span className="text-caption text-text-secondary font-mono">SYNTHETIC PRECISION UPLIFT</span>
          <span className="text-body font-mono font-semibold text-status-success">
            +{upliftPct}% accuracy gain
          </span>
        </div>
      </div>
    </div>
  )
}
