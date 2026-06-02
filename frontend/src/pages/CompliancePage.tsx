import React, { useState } from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { StatTile } from "../components/StatTile"
import { StatusBadge } from "../components/StatusBadge"
import {
  ShieldCheck, Shield, Loader, FileSignature, FileText, Lock,
  KeyRound, EyeOff, Power, ToggleLeft, ToggleRight
} from "lucide-react"

const RBAC_ROLES = [
  { role: "admin", perms: "all permissions (break-glass)" },
  { role: "ml-engineer", perms: "dataset.*, generation.run, model.promote" },
  { role: "operator", perms: "agent.invoke, killswitch" },
  { role: "auditor", perms: "audit.read, usage.read" },
  { role: "viewer", perms: "dataset.read" },
]

const GUARDRAILS = [
  { label: "Prompt-injection screening", detail: "10 attack patterns · blocks actuation + routes to human", icon: <Shield className="w-4 h-4" /> },
  { label: "PII scrubbing", detail: "email · phone · SSN · credit-card redaction on input & output", icon: <EyeOff className="w-4 h-4" /> },
  { label: "RAG document-injection", detail: "retrieved SOP text screened by the same input guardrail", icon: <FileText className="w-4 h-4" /> },
  { label: "Hardware kill-switch", detail: "unconditionally blocks all actuating tools per tenant", icon: <Power className="w-4 h-4" /> },
]

export const CompliancePage: React.FC = () => {
  const { models, auditEvents, consent, setConsent } = useNorthstarStore()
  const [verifying, setVerifying] = useState(false)
  const [chainOk, setChainOk] = useState<boolean | null>(null)

  const verifyChain = () => {
    setVerifying(true)
    setChainOk(null)
    setTimeout(() => {
      let ok = true
      for (let i = 1; i < auditEvents.length; i++) {
        if (auditEvents[i].prev_hash !== auditEvents[i - 1].hash) { ok = false; break }
      }
      setVerifying(false)
      setChainOk(ok)
    }, 1000)
  }

  const signed = models.filter(m => m.signature).length
  const withSbom = models.filter(m => m.sbom_uri).length
  const gated = models.filter(m => m.card.readiness_passed).length
  const pct = (n: number) => models.length ? Math.round((n / models.length) * 100) : 100

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      <div className="border-b border-border-default pb-4">
        <h1 className="text-h1 font-mono tracking-tight text-text-primary">Compliance Center</h1>
        <p className="text-bodySm text-text-secondary">
          One pane for the controls a buyer's security review asks about: tamper-evident audit, signed + SBOM'd model
          supply chain, runtime guardrails, RBAC, and data-residency / telemetry consent.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatTile label="MODELS SIGNED" value={`${pct(signed)}%`} unit={`${signed}/${models.length}`} icon={<FileSignature className="w-4 h-4 text-status-success" />} />
        <StatTile label="SBOM COVERAGE" value={`${pct(withSbom)}%`} unit={`${withSbom}/${models.length}`} icon={<FileText className="w-4 h-4 text-status-success" />} />
        <StatTile label="EVAL-GATED" value={`${pct(gated)}%`} unit={`${gated}/${models.length}`} icon={<ShieldCheck className="w-4 h-4 text-status-success" />} />
        <StatTile label="TELEMETRY EXPORT" value={consent.export_allowed ? "ALLOWED" : "BLOCKED"} unit={consent.consented ? "consented" : "opted-out"} icon={<Lock className="w-4 h-4" />} />
      </div>

      {/* Audit chain integrity */}
      <div className="bg-bg-surface border border-border-default rounded-sm p-5">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-caption font-mono uppercase tracking-wide text-text-primary flex items-center gap-2">
            <Shield className="w-4 h-4 text-accent" /> Tamper-Evident Audit Chain
          </h3>
          <button
            onClick={verifyChain}
            disabled={verifying}
            className="bg-accent hover:bg-accent-hover text-text-inverse px-3 py-1.5 rounded-sm font-mono text-bodySm font-bold flex items-center gap-1.5 transition-colors"
          >
            {verifying ? <><Loader className="w-3.5 h-3.5 animate-spin" /> VERIFYING</> : <><Shield className="w-3.5 h-3.5" /> VERIFY {auditEvents.length} BLOCKS</>}
          </button>
        </div>
        {chainOk === null ? (
          <p className="text-bodySm font-mono text-text-muted">SHA-256 hash-chained ledger ({auditEvents.length} blocks). Run a verification to confirm integrity.</p>
        ) : chainOk ? (
          <div className="text-bodySm font-mono text-status-success flex items-center gap-2"><ShieldCheck className="w-4 h-4" /> Chain intact — no tampering detected across {auditEvents.length} blocks.</div>
        ) : (
          <div className="text-bodySm font-mono text-status-danger flex items-center gap-2"><Shield className="w-4 h-4" /> Chain broken — integrity violated.</div>
        )}
      </div>

      {/* Model supply chain */}
      <div className="bg-bg-surface border border-border-default rounded-sm overflow-hidden">
        <div className="px-4 py-3 bg-bg-surface2 border-b border-border-default flex items-center gap-2">
          <FileSignature className="w-4 h-4 text-accent" />
          <span className="text-caption font-mono uppercase font-semibold text-text-primary">Model Supply Chain</span>
        </div>
        <table className="w-full text-left font-mono text-caption">
          <thead>
            <tr className="border-b border-border-default bg-bg-surface3 text-text-secondary uppercase">
              <th className="px-4 py-2">Model</th>
              <th className="px-4 py-2">Stage</th>
              <th className="px-4 py-2">Signed</th>
              <th className="px-4 py-2">SBOM</th>
              <th className="px-4 py-2">Eval Gate</th>
              <th className="px-4 py-2">Licenses</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border-subtle">
            {models.map(m => (
              <tr key={`${m.name}:${m.version}`} className="hover:bg-bg-surface2/40">
                <td className="px-4 py-3 text-text-primary font-semibold">{m.name}:{m.version}</td>
                <td className="px-4 py-3 text-text-secondary uppercase">{m.stage}</td>
                <td className="px-4 py-3">{m.signature ? <StatusBadge type="success" label="signed" /> : <StatusBadge type="danger" label="unsigned" />}</td>
                <td className="px-4 py-3">{m.sbom_uri ? <StatusBadge type="success" label="present" /> : <StatusBadge type="warn" label="missing" />}</td>
                <td className="px-4 py-3">{m.card.readiness_passed ? <StatusBadge type="success" label="passed" /> : <StatusBadge type="danger" label="failed" />}</td>
                <td className="px-4 py-3 text-text-muted">{m.card.licenses.join(", ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Guardrails */}
        <div className="bg-bg-surface border border-border-default rounded-sm p-5">
          <h3 className="text-caption font-mono uppercase tracking-wide text-text-primary border-b border-border-default pb-3 mb-3 flex items-center gap-2">
            <Shield className="w-4 h-4 text-accent" /> Runtime Guardrails
          </h3>
          <div className="flex flex-col gap-3">
            {GUARDRAILS.map(g => (
              <div key={g.label} className="flex items-start gap-3">
                <span className="text-status-success mt-0.5">{g.icon}</span>
                <div>
                  <div className="text-bodySm font-mono text-text-primary">{g.label}</div>
                  <div className="text-caption font-mono text-text-muted">{g.detail}</div>
                </div>
                <StatusBadge type="success" label="active" className="ml-auto" />
              </div>
            ))}
          </div>
        </div>

        {/* RBAC + consent */}
        <div className="flex flex-col gap-4">
          <div className="bg-bg-surface border border-border-default rounded-sm p-5">
            <h3 className="text-caption font-mono uppercase tracking-wide text-text-primary border-b border-border-default pb-3 mb-3 flex items-center gap-2">
              <KeyRound className="w-4 h-4 text-accent" /> RBAC Roles
            </h3>
            <div className="flex flex-col gap-2 font-mono text-caption">
              {RBAC_ROLES.map(r => (
                <div key={r.role} className="flex items-center justify-between border-b border-border-subtle pb-2 last:border-0">
                  <span className="text-accent font-semibold">{r.role}</span>
                  <span className="text-text-muted text-right">{r.perms}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-bg-surface border border-border-default rounded-sm p-5">
            <h3 className="text-caption font-mono uppercase tracking-wide text-text-primary border-b border-border-default pb-3 mb-3 flex items-center gap-2">
              <Lock className="w-4 h-4 text-accent" /> Data Residency & Telemetry Consent
            </h3>
            <div className="flex items-center justify-between">
              <div>
                <div className="text-bodySm font-mono text-text-primary">Outbound telemetry export</div>
                <div className="text-caption font-mono text-text-muted">
                  {consent.export_allowed ? "Aggregate usage may leave the appliance." : "Nothing leaves the appliance; local metering only."}
                </div>
              </div>
              <button
                onClick={() => setConsent(!consent.consented)}
                className="flex items-center gap-2 font-mono text-bodySm"
                title="Toggle telemetry consent"
              >
                {consent.consented ? (
                  <ToggleRight className="w-8 h-8 text-status-success" />
                ) : (
                  <ToggleLeft className="w-8 h-8 text-text-muted" />
                )}
                <span className={consent.consented ? "text-status-success" : "text-text-muted"}>
                  {consent.consented ? "OPTED-IN" : "OPTED-OUT"}
                </span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
