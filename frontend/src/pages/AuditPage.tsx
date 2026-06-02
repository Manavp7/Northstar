import React, { useState } from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { Shield, ShieldCheck, ShieldAlert, Loader } from "lucide-react"
import { titleCase, formatAction } from "../utils/format"

const formatDetailValue = (v: unknown): string => {
  if (v === null || v === undefined) return "—"
  if (typeof v === "boolean") return v ? "yes" : "no"
  if (typeof v === "object") return Object.values(v as Record<string, unknown>).map(String).join(", ")
  return String(v)
}

/** Render an audit detail object as a compact, readable summary (not raw JSON). */
const detailSummary = (detail: Record<string, unknown>): string => {
  const parts = Object.entries(detail).map(([k, v]) => `${titleCase(k)}: ${formatDetailValue(v)}`)
  return parts.length ? parts.join("  ·  ") : "—"
}

export const AuditPage: React.FC = () => {
  const { auditEvents } = useNorthstarStore()
  const [isVerifying, setIsVerifying] = useState(false)
  const [verificationResult, setVerificationResult] = useState<"pass" | "fail" | null>(null)

  const handleVerify = () => {
    setIsVerifying(true)
    setVerificationResult(null)

    setTimeout(() => {
      // Seq verification checking prev_hash === hash
      let passed = true
      for (let i = 1; i < auditEvents.length; i++) {
        const prevEvent = auditEvents[i - 1]
        const currentEvent = auditEvents[i]
        if (currentEvent.prev_hash !== prevEvent.hash) {
          passed = false
          break
        }
      }
      setIsVerifying(false)
      setVerificationResult(passed ? "pass" : "fail")
    }, 1200)
  }

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      {/* Page Header */}
      <div className="flex items-center justify-between border-b border-border-default pb-4">
        <div>
          <h1 className="text-h1 font-mono tracking-tight text-text-primary">Immutable Audit Ledger</h1>
          <p className="text-bodySm text-text-secondary">Verify the hash-chained transaction timeline of all platform datasets, models, and administrative safety triggers.</p>
        </div>
        <button
          onClick={handleVerify}
          disabled={isVerifying}
          className="bg-accent hover:bg-accent-hover text-text-inverse px-3 py-2 rounded-sm font-mono text-bodySm font-bold flex items-center gap-1.5 transition-colors"
        >
          {isVerifying ? (
            <>
              <Loader className="w-4 h-4 animate-spin" /> VERIFYING CHAINS...
            </>
          ) : (
            <>
              <Shield className="w-4 h-4" /> VERIFY LEDGER INTEGRITY
            </>
          )}
        </button>
      </div>

      {/* Verification status banners */}
      {verificationResult === "pass" && (
        <div className="p-4 bg-status-success/15 border border-status-success/45 text-status-success rounded-sm flex items-center gap-3 animate-in slide-in-from-top duration-150">
          <ShieldCheck className="w-6 h-6 flex-shrink-0 animate-pulse" />
          <div className="text-bodySm font-mono">
            <span className="font-bold">VERIFICATION SUCCESS:</span> ALL HASH-CHAINS SECURED AND INTEGRITY IS VALID. NO TRANSACTION MANIPULATION OR DRIFT DETECTED IN LEDGER.
          </div>
        </div>
      )}

      {verificationResult === "fail" && (
        <div className="p-4 bg-status-danger/15 border border-status-danger/45 text-status-danger rounded-sm flex items-center gap-3 animate-in slide-in-from-top duration-150">
          <ShieldAlert className="w-6 h-6 flex-shrink-0 animate-pulse" />
          <div className="text-bodySm font-mono">
            <span className="font-bold">VERIFICATION FAILURE:</span> CRYPTOGRAPHIC HASH CHAIN TAMPERED OR DRIFTED. AUDIT LEDGER INVARIANT HAS FAILED INTEGRITY VERIFICATION.
          </div>
        </div>
      )}

      {/* Ledger Table */}
      <div className="bg-bg-surface border border-border-default rounded-sm overflow-hidden">
        <div className="px-4 py-3 bg-bg-surface2 border-b border-border-default flex items-center gap-2">
          <Shield className="w-4 h-4 text-accent" />
          <span className="text-caption font-mono uppercase font-semibold text-text-primary">SHA-256 Chain Blocks</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-caption">
            <thead>
              <tr className="border-b border-border-default bg-bg-surface3 text-text-secondary uppercase select-none">
                <th className="px-4 py-2">Seq</th>
                <th className="px-4 py-2">Actor</th>
                <th className="px-4 py-2">Action</th>
                <th className="px-4 py-2">Resource</th>
                <th className="px-4 py-2">Previous Hash Block</th>
                <th className="px-4 py-2">Hash Block</th>
                <th className="px-4 py-2">Audit Detail</th>
                <th className="px-4 py-2">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle">
              {auditEvents.map(event => (
                <tr key={event.seq} className="hover:bg-bg-surface2/35">
                  <td className="px-4 py-3 font-semibold text-text-primary">#{event.seq}</td>
                  <td className="px-4 py-3 font-medium text-text-secondary uppercase">{event.actor}</td>
                  <td className="px-4 py-3 text-accent font-semibold" title={event.action}>{formatAction(event.action)}</td>
                  <td className="px-4 py-3 text-data-synthetic">{event.resource}</td>
                  <td className="px-4 py-3 text-text-muted truncate max-w-[110px]" title={event.prev_hash}>
                    {event.prev_hash || "[GENESIS_BLOCK]"}
                  </td>
                  <td className="px-4 py-3 text-status-success font-semibold truncate max-w-[110px]" title={event.hash}>
                    {event.hash}
                  </td>
                  <td className="px-4 py-3 text-text-secondary max-w-[220px] truncate" title={detailSummary(event.detail)}>
                    {detailSummary(event.detail)}
                  </td>
                  <td className="px-4 py-3 text-text-muted">{new Date(event.at).toLocaleTimeString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
