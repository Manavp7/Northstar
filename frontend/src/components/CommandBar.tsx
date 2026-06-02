import React from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { ShieldAlert, Cpu, Radio, Power, Layers, UserCircle2 } from "lucide-react"
import { cn } from "../utils/cn"

export const CommandBar: React.FC = () => {
  const {
    tenantId,
    setTenantId,
    mode,
    setMode,
    killswitchEngaged,
    toggleKillswitch,
    serverHealth,
    checkHealth,
    refreshAll,
    authToken,
  } = useNorthstarStore()

  const tenants = ["acme-weld", "line3-automotive", "tesla-chassis", "demo"]

  const handleModeChange = async (newMode: "mock" | "real") => {
    if (newMode === "real") {
      await checkHealth()
    }
    setMode(newMode)
  }

  const handleTenantChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    setTenantId(e.target.value)
    setTimeout(() => refreshAll(), 100)
  }

  return (
    <div className="h-14 border-b border-border-default bg-bg-surface flex items-center justify-between px-6 select-none">
      {/* Search / Tenant switcher */}
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-text-muted" />
          <span className="text-caption font-mono text-text-secondary uppercase">Tenant Context:</span>
          <select
            value={tenantId}
            onChange={handleTenantChange}
            className="bg-bg-surface2 border border-border-default text-text-primary text-bodySm font-mono px-2 py-0.5 rounded-sm focus:border-accent outline-none cursor-pointer"
          >
            {tenants.map(t => (
              <option key={t} value={t}>
                {t.toUpperCase()}
              </option>
            ))}
          </select>
        </div>

        {/* Identity / auth context */}
        <div
          className="flex items-center gap-1.5 text-caption font-mono text-text-secondary border-l border-border-default pl-4"
          title={authToken ? "Bearer JWT attached to all requests (console-operator)" : (mode === "real" ? "Real mode — no token (auth disabled on appliance)" : "AUTH disabled — local mock dev (admin)")}
        >
          <UserCircle2 className="w-4 h-4 text-text-muted" />
          <span className="text-text-muted">IDENTITY:</span>
          <span className="text-text-primary">{authToken ? "jwt:console-operator" : "local-dev"}</span>
          <span
            className={cn(
              "px-1.5 py-0.5 rounded-sm border uppercase tracking-wide",
              authToken
                ? "bg-status-success/10 text-status-success border-status-success/20"
                : "bg-status-neutral/10 text-text-secondary border-border-default"
            )}
          >
            {authToken ? "AUTH ON" : "AUTH OFF"}
          </span>
        </div>
      </div>

      {/* Mode selectors & safety indicators */}
      <div className="flex items-center gap-6">
        {/* Server connection health flags */}
        <div className="flex items-center gap-2 text-caption font-mono">
          <span className="text-text-muted">SERVERS:</span>
          <span
            title={serverHealth.factory ? "Cosmos Factory API: ONLINE" : "Cosmos Factory API: UNREACHABLE"}
            className={cn(
              "w-2 h-2 rounded-full",
              serverHealth.factory ? "bg-status-success animate-pulse" : "bg-border-strong"
            )}
          />
          <span className="text-text-muted">F</span>
          <span
            title={serverHealth.brain ? "Nemotron Brain API: ONLINE" : "Nemotron Brain API: UNREACHABLE"}
            className={cn(
              "w-2 h-2 rounded-full",
              serverHealth.brain ? "bg-status-success animate-pulse" : "bg-border-strong"
            )}
          />
          <span className="text-text-muted">B</span>
        </div>

        {/* MODE=mock|real switch */}
        <div className="flex items-center gap-1.5 border border-border-default bg-bg-base p-0.5 rounded-sm">
          <button
            onClick={() => handleModeChange("mock")}
            className={cn(
              "px-2 py-1 text-caption font-mono font-medium rounded-sm transition-all",
              mode === "mock"
                ? "bg-bg-surface3 text-text-primary border border-border-subtle"
                : "text-text-muted hover:text-text-secondary"
            )}
          >
            <Cpu className="w-3.5 h-3.5 inline mr-1" />
            MOCK
          </button>
          <button
            onClick={() => handleModeChange("real")}
            className={cn(
              "px-2 py-1 text-caption font-mono font-medium rounded-sm transition-all",
              mode === "real"
                ? "bg-accent text-text-inverse"
                : "text-text-muted hover:text-text-secondary"
            )}
          >
            <Radio className="w-3.5 h-3.5 inline mr-1" />
            REAL (NIM)
          </button>
        </div>

        {/* Global Flashing KillSwitch indicator */}
        <div className="flex items-center gap-3 border-l border-border-default pl-4">
          <div
            className={cn(
              "flex items-center gap-1.5 px-3 py-1 rounded-sm border transition-all duration-300",
              killswitchEngaged
                ? "bg-status-danger/10 border-status-danger text-status-danger animate-pulse font-bold"
                : "bg-bg-base border-border-default text-status-success font-medium"
            )}
          >
            <ShieldAlert className="w-4 h-4" />
            <span className="text-caption font-mono uppercase tracking-wider">
              {killswitchEngaged ? "LINE HALTED (KILLSWITCH ENGAGED)" : "SAFE LINE ARMED"}
            </span>
          </div>

          <button
            onClick={() => toggleKillswitch(!killswitchEngaged)}
            className={cn(
              "p-1.5 rounded-sm border font-mono text-caption transition-colors flex items-center justify-center",
              killswitchEngaged
                ? "bg-status-success/20 text-status-success hover:bg-status-success/30 border-status-success/30"
                : "bg-status-danger/20 text-status-danger hover:bg-status-danger/30 border-status-danger/30"
            )}
            title={killswitchEngaged ? "De-escalate safety stop" : "EMERGENCY SAFETY SHUTDOWN"}
          >
            <Power className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  )
}
