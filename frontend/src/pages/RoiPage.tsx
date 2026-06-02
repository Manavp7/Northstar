import React, { useState } from "react"
import { StatTile } from "../components/StatTile"
import { Calculator, DollarSign, TrendingUp, Clock, ShieldCheck } from "lucide-react"

interface InputRowProps {
  label: string
  hint?: string
  value: number
  min: number
  max: number
  step: number
  prefix?: string
  suffix?: string
  onChange: (v: number) => void
}

const InputRow: React.FC<InputRowProps> = ({ label, hint, value, min, max, step, prefix, suffix, onChange }) => (
  <div className="flex flex-col gap-1.5 border-b border-border-subtle pb-3 last:border-0">
    <div className="flex items-center justify-between">
      <div>
        <span className="text-bodySm font-mono text-text-primary">{label}</span>
        {hint && <span className="block text-caption font-mono text-text-muted">{hint}</span>}
      </div>
      <div className="flex items-center gap-1 font-mono text-bodySm">
        {prefix && <span className="text-text-muted">{prefix}</span>}
        <input
          type="number"
          value={value}
          min={min}
          max={max}
          step={step}
          onChange={e => onChange(Number(e.target.value))}
          className="w-28 bg-bg-base border border-border-default rounded-sm px-2 py-1 text-right text-text-primary focus:border-border-focus outline-none"
        />
        {suffix && <span className="text-text-muted">{suffix}</span>}
      </div>
    </div>
    <input
      type="range"
      min={min}
      max={max}
      step={step}
      value={value}
      onChange={e => onChange(Number(e.target.value))}
      className="w-full accent-accent"
    />
  </div>
)

const fmt = (n: number) =>
  n.toLocaleString("en-US", { maximumFractionDigits: 0 })
const usd = (n: number) =>
  "$" + n.toLocaleString("en-US", { maximumFractionDigits: 0 })

export const RoiPage: React.FC = () => {
  const [partsPerDay, setPartsPerDay] = useState(8000)
  const [workingDays, setWorkingDays] = useState(250)
  const [defectRate, setDefectRate] = useState(4)        // %
  const [baselineEscape, setBaselineEscape] = useState(8) // % of defects that escape today
  const [platformRecall, setPlatformRecall] = useState(99) // %
  const [costPerEscape, setCostPerEscape] = useState(950)
  const [inspectors, setInspectors] = useState(6)
  const [inspectorCost, setInspectorCost] = useState(68000)
  const [autoFraction, setAutoFraction] = useState(50)   // % of inspector labor offset
  const [platformCost, setPlatformCost] = useState(195000)

  const annualParts = partsPerDay * workingDays
  const defectiveParts = annualParts * (defectRate / 100)
  const escapesNow = defectiveParts * (baselineEscape / 100)
  const escapesWithPlatform = defectiveParts * (1 - platformRecall / 100)
  const escapesAvoided = Math.max(0, escapesNow - escapesWithPlatform)

  const qualitySavings = escapesAvoided * costPerEscape
  const laborSavings = inspectors * (autoFraction / 100) * inspectorCost
  const grossBenefit = qualitySavings + laborSavings
  const netBenefit = grossBenefit - platformCost
  const roiPct = platformCost > 0 ? (netBenefit / platformCost) * 100 : 0
  const paybackMonths = grossBenefit > 0 ? platformCost / (grossBenefit / 12) : Infinity

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      <div className="border-b border-border-default pb-4">
        <h1 className="text-h1 font-mono tracking-tight text-text-primary">ROI Calculator</h1>
        <p className="text-bodySm text-text-secondary">
          Model the business case for a vertical. Quality savings (escaped-defect avoidance) plus labor offset, net of
          the platform's annual cost. Everything recomputes live.
        </p>
      </div>

      {/* Outcome tiles */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatTile
          label="NET ANNUAL BENEFIT"
          value={usd(netBenefit)}
          unit="USD / yr"
          icon={<DollarSign className={"w-4 h-4 " + (netBenefit >= 0 ? "text-status-success" : "text-status-danger")} />}
        />
        <StatTile label="ROI" value={`${roiPct.toFixed(0)}%`} unit="annual" icon={<TrendingUp className="w-4 h-4 text-status-success" />} />
        <StatTile
          label="PAYBACK PERIOD"
          value={isFinite(paybackMonths) ? paybackMonths.toFixed(1) : "—"}
          unit="months"
          icon={<Clock className="w-4 h-4" />}
        />
        <StatTile label="DEFECT ESCAPES AVOIDED" value={fmt(escapesAvoided)} unit="parts / yr" icon={<ShieldCheck className="w-4 h-4 text-status-success" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Inputs */}
        <div className="bg-bg-surface border border-border-default rounded-sm p-5">
          <h3 className="text-caption font-mono uppercase tracking-wide text-text-primary border-b border-border-default pb-3 mb-4 flex items-center gap-2">
            <Calculator className="w-4 h-4 text-accent" /> Assumptions
          </h3>
          <div className="flex flex-col gap-3">
            <InputRow label="Parts inspected / day" value={partsPerDay} min={500} max={50000} step={500} onChange={setPartsPerDay} />
            <InputRow label="Working days / year" value={workingDays} min={200} max={365} step={5} onChange={setWorkingDays} />
            <InputRow label="Defect rate" suffix="%" value={defectRate} min={0.5} max={20} step={0.5} onChange={setDefectRate} />
            <InputRow label="Defect escape rate (today)" hint="share of defects shipped under current QC" suffix="%" value={baselineEscape} min={1} max={40} step={1} onChange={setBaselineEscape} />
            <InputRow label="Platform recall" hint="defects detected by the gated model" suffix="%" value={platformRecall} min={90} max={99.9} step={0.1} onChange={setPlatformRecall} />
            <InputRow label="Cost per escaped defect" prefix="$" value={costPerEscape} min={50} max={10000} step={50} onChange={setCostPerEscape} />
            <InputRow label="Manual inspectors" value={inspectors} min={0} max={50} step={1} onChange={setInspectors} />
            <InputRow label="Annual cost / inspector" prefix="$" value={inspectorCost} min={30000} max={150000} step={1000} onChange={setInspectorCost} />
            <InputRow label="Labor automated" hint="share of inspection labor offset" suffix="%" value={autoFraction} min={0} max={100} step={5} onChange={setAutoFraction} />
            <InputRow label="Platform annual cost" hint="license + amortized GPU + ops" prefix="$" value={platformCost} min={50000} max={1000000} step={5000} onChange={setPlatformCost} />
          </div>
        </div>

        {/* Breakdown */}
        <div className="flex flex-col gap-4">
          <div className="bg-bg-surface border border-border-default rounded-sm p-5">
            <h3 className="text-caption font-mono uppercase tracking-wide text-text-primary border-b border-border-default pb-3 mb-4">
              Benefit Breakdown
            </h3>
            <div className="flex flex-col gap-3 font-mono text-bodySm">
              <div className="flex justify-between text-text-secondary">
                <span>Parts inspected / year</span>
                <span className="text-text-primary">{fmt(annualParts)}</span>
              </div>
              <div className="flex justify-between text-text-secondary">
                <span>Defective parts / year</span>
                <span className="text-text-primary">{fmt(defectiveParts)}</span>
              </div>
              <div className="flex justify-between text-text-secondary border-b border-border-subtle pb-3">
                <span>Escapes: today → with platform</span>
                <span className="text-text-primary">{fmt(escapesNow)} → {fmt(escapesWithPlatform)}</span>
              </div>
              <div className="flex justify-between text-text-secondary">
                <span>Quality savings (avoided escapes)</span>
                <span className="text-status-success font-semibold">{usd(qualitySavings)}</span>
              </div>
              <div className="flex justify-between text-text-secondary">
                <span>Labor savings (offset inspectors)</span>
                <span className="text-status-success font-semibold">{usd(laborSavings)}</span>
              </div>
              <div className="flex justify-between text-text-secondary border-b border-border-subtle pb-3">
                <span>Gross annual benefit</span>
                <span className="text-text-primary font-semibold">{usd(grossBenefit)}</span>
              </div>
              <div className="flex justify-between text-text-secondary">
                <span>Less: platform annual cost</span>
                <span className="text-status-danger">-{usd(platformCost)}</span>
              </div>
              <div className="flex justify-between pt-2 font-bold text-text-primary">
                <span>NET ANNUAL BENEFIT</span>
                <span className={netBenefit >= 0 ? "text-status-success text-h3" : "text-status-danger text-h3"}>{usd(netBenefit)}</span>
              </div>
            </div>
          </div>

          <div className="bg-bg-surface2 border border-border-subtle rounded-sm p-4 text-caption font-mono text-text-muted">
            Illustrative model with editable assumptions — not a quote. Quality savings assume avoided escaped defects are
            valued at the per-escape cost (warranty, recall, scrap, line-down). Labor savings assume the modeled share of
            manual inspection is offset, not necessarily eliminated.
          </div>
        </div>
      </div>
    </div>
  )
}
