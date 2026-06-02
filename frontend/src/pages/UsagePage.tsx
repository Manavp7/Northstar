import React from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { StatTile } from "../components/StatTile"
import { BarChart, DollarSign, Users, Award } from "lucide-react"

export const UsagePage: React.FC = () => {
  const { usageRecord } = useNorthstarStore()

  // Calculate pricing
  const gpuRate = 4.25 // $4.25 per GPU-hour (rented B200 / H200 equivalent)
  const agentRunRate = 0.05 // $0.05 per Agent run trace cycle
  const seatRate = 120.00 // $120.00 per engineer seat / month
  const sampleRate = 0.002 // $0.002 per synthetic sample created

  const totalGpuCost = usageRecord.gpu_hours * gpuRate
  const totalAgentCost = usageRecord.agent_runs * agentRunRate
  const totalSeatsCost = usageRecord.seats * seatRate
  const totalSamplesCost = usageRecord.generation_samples * sampleRate

  const netSpend = totalGpuCost + totalAgentCost + totalSeatsCost + totalSamplesCost

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      {/* Page Header */}
      <div>
        <h1 className="text-h1 font-mono tracking-tight text-text-primary">Resource Usage & Metering</h1>
        <p className="text-bodySm text-text-secondary">Track real-time tenant compute consumption (GPU hours), agent cycles, seat licenses, and billing forecasts.</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatTile
          label="COMPUTE GPU HOURS"
          value={usageRecord.gpu_hours.toFixed(3)}
          unit="Hrs"
          icon={<Award className="w-4 h-4" />}
        />
        <StatTile
          label="SYNTHETIC SAMPLES"
          value={usageRecord.generation_samples}
          unit="samples"
          icon={<BarChart className="w-4 h-4" />}
        />
        <StatTile
          label="SEATS ASSIGNED"
          value={usageRecord.seats}
          unit="seats"
          icon={<Users className="w-4 h-4" />}
        />
        <StatTile
          label="CUMULATIVE FORECAST SPEND"
          value={`$${netSpend.toFixed(2)}`}
          unit="USD"
          icon={<DollarSign className="w-4 h-4 text-status-success" />}
        />
      </div>

      {/* Billable breakdown details */}
      <div className="bg-bg-surface border border-border-default rounded-sm p-6">
        <h3 className="text-caption font-mono uppercase tracking-wide text-text-primary border-b border-border-default pb-3 mb-4">
          Usage Line Items Breakdown
        </h3>

        <div className="flex flex-col gap-3 font-mono text-bodySm">
          {/* GPU line item */}
          <div className="flex items-center justify-between border-b border-border-subtle pb-2 text-text-secondary">
            <span>GPU Hours compute consumption (H200/B200 equivalency):</span>
            <div className="text-right">
              <span className="text-text-primary font-semibold">{usageRecord.gpu_hours.toFixed(3)} hrs</span>
              <span className="text-text-muted text-caption ml-2">@ ${gpuRate}/hr</span>
              <span className="text-status-success font-semibold ml-6">${totalGpuCost.toFixed(2)}</span>
            </div>
          </div>

          {/* Agent runs line item */}
          <div className="flex items-center justify-between border-b border-border-subtle pb-2 text-text-secondary">
            <span>Multimodal Nemotron inference agent cycles (Nano/Super):</span>
            <div className="text-right">
              <span className="text-text-primary font-semibold">{usageRecord.agent_runs} runs</span>
              <span className="text-text-muted text-caption ml-2">@ ${agentRunRate}/run</span>
              <span className="text-status-success font-semibold ml-6">${totalAgentCost.toFixed(2)}</span>
            </div>
          </div>

          {/* Engineer seats line item */}
          <div className="flex items-center justify-between border-b border-border-subtle pb-2 text-text-secondary">
            <span>Assigned seat licenses (RBAC engineers & operators):</span>
            <div className="text-right">
              <span className="text-text-primary font-semibold">{usageRecord.seats} seats</span>
              <span className="text-text-muted text-caption ml-2">@ ${seatRate}/mo</span>
              <span className="text-status-success font-semibold ml-6">${totalSeatsCost.toFixed(2)}</span>
            </div>
          </div>

          {/* Synthetic sample generation line item */}
          <div className="flex items-center justify-between border-b border-border-subtle pb-2 text-text-secondary">
            <span>Cosmos synthetic sample generation volume (auto-criticized):</span>
            <div className="text-right">
              <span className="text-text-primary font-semibold">{usageRecord.generation_samples} samples</span>
              <span className="text-text-muted text-caption ml-2">@ ${sampleRate}/sample</span>
              <span className="text-status-success font-semibold ml-6">${totalSamplesCost.toFixed(2)}</span>
            </div>
          </div>

          {/* NET SUM FORECAST */}
          <div className="flex items-center justify-between pt-3 font-bold text-text-primary">
            <span>FORECAST BILL TOTAL (CURRENT NET CYCLE):</span>
            <span className="text-h2 font-mono text-status-success">${netSpend.toFixed(2)} USD</span>
          </div>
        </div>
      </div>
    </div>
  )
}
