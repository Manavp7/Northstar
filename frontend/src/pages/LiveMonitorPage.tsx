import React from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { StatTile } from "../components/StatTile"
import { Activity, Cpu, ShieldCheck, Zap, Server } from "lucide-react"

export const LiveMonitorPage: React.FC = () => {
  const { agentRuns, usageRecord, mode, serverHealth } = useNorthstarStore()

  // Calculate live statistics
  const recentRuns = agentRuns.slice(-5).reverse()
  const humanEscalations = agentRuns.filter(r => r.needs_human).length
  const passRate = agentRuns.length > 0 
    ? ((agentRuns.filter(r => r.success && !r.needs_human).length / agentRuns.length) * 100).toFixed(0) 
    : "100"

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      {/* Page Header */}
      <div>
        <h1 className="text-h1 font-mono tracking-tight text-text-primary">Live Telemetry Monitor</h1>
        <p className="text-bodySm text-text-secondary">Observe real-time edge performance, inference latency distribution, and router complexity allocation.</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatTile
          label="INSPECTION RUNS"
          value={usageRecord.agent_runs}
          icon={<Activity className="w-4 h-4" />}
          delta={{ value: "+24%", direction: "up", type: "good" }}
        />
        <StatTile
          label="NOMINAL PASS RATE"
          value={`${passRate}%`}
          icon={<ShieldCheck className="w-4 h-4 text-status-success" />}
        />
        <StatTile
          label="HUMAN REVIEW CALLS"
          value={humanEscalations}
          icon={<Zap className="w-4 h-4 text-status-warn" />}
        />
        <StatTile
          label="ROUTED RATIO (ULTRA)"
          value={agentRuns.filter(r => r.steps.some(s => s.model?.includes("ultra"))).length}
          unit="runs"
          icon={<Cpu className="w-4 h-4" />}
        />
      </div>

      {/* Charts and Router allocation */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 p-6 bg-bg-surface border border-border-default rounded-sm">
          <h3 className="text-caption font-mono uppercase tracking-wide text-text-secondary mb-4 flex items-center gap-1.5 border-b border-border-default pb-2">
            <Server className="w-4 h-4 text-accent" /> Live Inference Latency SLO
          </h3>
          
          {/* Stylized CSS SVG chart for that high-precision telemetry feel */}
          <div className="h-44 flex flex-col justify-between relative mt-4 border border-border-subtle p-3 rounded-sm bg-bg-base/50">
            {/* Grid background */}
            <div className="absolute inset-0 bg-[linear-gradient(to_right,#1F262E_1px,transparent_1px),linear-gradient(to_bottom,#1F262E_1px,transparent_1px)] bg-[size:20px_20px] opacity-15" />
            
            <div className="flex items-center justify-between text-caption font-mono text-text-muted z-10 select-none">
              <span>90ms (SLO CEILING)</span>
              <span>SLO MET</span>
            </div>

            {/* Simulated latency spark wave */}
            <svg className="w-full h-24 z-10 opacity-70" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 100">
              <path d="M 0 50 L 50 48 L 100 52 L 150 45 L 200 48 L 250 82 L 300 40 L 350 42 L 400 48 L 450 41 L 500 45" fill="none" stroke="#4F8CFF" strokeWidth="2" />
              <path d="M 0 50 L 50 48 L 100 52 L 150 45 L 200 48 L 250 82 L 300 40 L 350 42 L 400 48 L 450 41 L 500 45 L 500 100 L 0 100 Z" fill="url(#latencyGrad)" opacity="0.1" />
              <defs>
                <linearGradient id="latencyGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#4F8CFF" />
                  <stop offset="100%" stopColor="#4F8CFF" stopOpacity="0" />
                </linearGradient>
              </defs>
              {/* Highlight anomalous peak representing Ultra model routing */}
              <circle cx="250" cy="82" r="4" fill="#F59E0B" className="animate-pulse" />
            </svg>

            <div className="flex items-center justify-between text-caption font-mono text-text-muted z-10 select-none">
              <span>0ms (BASE CAPTION)</span>
              <span className="text-status-warn font-semibold">▲ ANOMALOUS ROUTING DEVIATION DETECTED</span>
            </div>
          </div>
        </div>

        {/* Live server health monitor */}
        <div className="lg:col-span-1 p-6 bg-bg-surface border border-border-default rounded-sm flex flex-col gap-4">
          <h3 className="text-caption font-mono uppercase tracking-wide text-text-secondary border-b border-border-default pb-2">
            Engine Health Log
          </h3>
          <div className="flex flex-col gap-3 font-mono text-caption">
            <div className="flex items-center justify-between border-b border-border-subtle pb-2">
              <span className="text-text-secondary">COSMOS-FACTORY-E1:</span>
              <span className={serverHealth.factory ? "text-status-success" : "text-status-danger"}>
                {serverHealth.factory ? "ONLINE :8001" : "OFFLINE fallback"}
              </span>
            </div>
            <div className="flex items-center justify-between border-b border-border-subtle pb-2">
              <span className="text-text-secondary">NEMOTRON-BRAIN-E2:</span>
              <span className={serverHealth.brain ? "text-status-success" : "text-status-danger"}>
                {serverHealth.brain ? "ONLINE :8002" : "OFFLINE fallback"}
              </span>
            </div>
            <div className="flex items-center justify-between border-b border-border-subtle pb-2">
              <span className="text-text-secondary">CONNECTION MODE:</span>
              <span className="text-accent">{mode.toUpperCase()}</span>
            </div>
          </div>

          <div className="mt-4">
            <h4 className="text-caption font-mono uppercase text-text-muted mb-2">Recent Run Feed</h4>
            {recentRuns.length === 0 ? (
              <div className="text-caption text-text-muted font-mono py-2 italic">Waiting for telemetry frames...</div>
            ) : (
              <div className="flex flex-col gap-2 max-h-[200px] overflow-y-auto">
                {recentRuns.map(run => (
                  <div key={run.run_id} className="p-2 bg-bg-base border border-border-subtle rounded-sm font-mono text-caption flex items-center justify-between">
                    <span className="truncate max-w-[120px] text-text-primary">{run.objective}</span>
                    <span className={run.success ? "text-status-success" : "text-status-warn"}>
                      {run.success ? "NOMINAL" : "ESC_REVIEW"}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
