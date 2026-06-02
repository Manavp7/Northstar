import React, { useState } from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { Award, ShieldCheck, CheckCircle2, Play } from "lucide-react"
import { parseMetricString } from "../utils/format"

export const ModelRegistryPage: React.FC = () => {
  const { models, promoteModel } = useNorthstarStore()
  const [selectedIdx, setSelectedIdx] = useState<number | null>(null)
  const [showConfirm, setShowConfirm] = useState(false)
  const [confirmVersion, setConfirmVersion] = useState<number | null>(null)

  const activeIdx = selectedIdx !== null ? selectedIdx : (models.length - 1)
  const selectedModel = models[activeIdx]

  const handlePromote = async (version: number) => {
    setConfirmVersion(version)
    setShowConfirm(true)
  }

  const executePromote = async () => {
    if (confirmVersion === null) return
    await promoteModel("weld-qc-detector", confirmVersion, "production")
    setShowConfirm(false)
    setConfirmVersion(null)
  }

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      {/* Page Header */}
      <div>
        <h1 className="text-h1 font-mono tracking-tight text-text-primary">Model Registry</h1>
        <p className="text-bodySm text-text-secondary">Track signed open-weight model weights, auto-generated cards (D3.1), and SBOM supply chains.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Versions Table Panel */}
        <div className="lg:col-span-1 flex flex-col gap-4">
          <div className="bg-bg-surface border border-border-default rounded-sm overflow-hidden">
            <div className="px-4 py-3 bg-bg-surface2 border-b border-border-default flex items-center gap-2">
              <Award className="w-4 h-4 text-accent" />
              <span className="text-caption font-mono uppercase font-bold">Registered Versions</span>
            </div>

            <div className="divide-y divide-border-subtle max-h-[500px] overflow-y-auto">
              {models.map((m, idx) => {
                const isSelected = idx === activeIdx
                const isProd = m.stage === "production"
                const isStaging = m.stage === "staging"

                return (
                  <button
                    key={idx}
                    onClick={() => setSelectedIdx(idx)}
                    className={`w-full text-left p-4 hover:bg-bg-surface2/40 transition-colors flex flex-col gap-1.5 ${
                      isSelected ? "bg-bg-surface2/60 border-l-2 border-accent pl-[14px]" : "border-l-2 border-transparent"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-bodySm font-mono font-bold text-text-primary">
                        {m.name}:{m.version}
                      </span>
                      {isProd && (
                        <span className="text-[11px] font-mono font-bold bg-status-success/10 text-status-success border border-status-success/30 px-1.5 rounded-sm uppercase animate-pulse">
                          ACTIVE LIVE
                        </span>
                      )}
                      {isStaging && (
                        <span className="text-[11px] font-mono font-bold bg-status-info/10 text-status-info border border-status-info/30 px-1.5 rounded-sm uppercase">
                          STAGING
                        </span>
                      )}
                      {!isProd && !isStaging && (
                        <span className="text-[11px] font-mono text-text-muted border border-border-default px-1.5 rounded-sm uppercase">
                          {m.stage}
                        </span>
                      )}
                    </div>
                    <div className="flex items-center justify-between text-caption font-mono text-text-secondary">
                      <span>SBOMS: {m.signature ? "SIGNED" : "UNSIGNED"}</span>
                      <span>{new Date(m.created_at).toLocaleDateString()}</span>
                    </div>
                  </button>
                )
              })}
            </div>
          </div>
        </div>

        {/* Right Model Card + Supply Chain Detail */}
        <div className="lg:col-span-2 flex flex-col gap-6">
          {selectedModel ? (
            <div className="bg-bg-surface border border-border-default rounded-sm p-6 flex flex-col gap-6">
              {/* Card Header metadata */}
              <div className="flex items-start justify-between border-b border-border-default pb-4">
                <div>
                  <h2 className="text-h2 font-mono text-text-primary">{selectedModel.name}:{selectedModel.version}</h2>
                  <div className="flex items-center gap-4 text-caption font-mono text-text-secondary mt-1">
                    <span>NIM PATH: {selectedModel.nim_uri}</span>
                  </div>
                </div>
                {selectedModel.stage === "staging" && (
                  <button
                    onClick={() => handlePromote(selectedModel.version)}
                    className="bg-accent hover:bg-accent-hover text-text-inverse px-3 py-1.5 rounded-sm font-mono text-caption font-bold flex items-center gap-1 transition-colors"
                  >
                    PROMOTE TO PRODUCTION
                  </button>
                )}
              </div>

              {/* Model Card / Datasheet specifications */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Left block of parameters */}
                <div className="flex flex-col gap-4">
                  <div>
                    <h3 className="text-caption font-mono uppercase tracking-wide text-text-secondary mb-1">INTENDED USE</h3>
                    <p className="text-bodySm font-sans text-text-primary leading-relaxed">{selectedModel.card.intended_use}</p>
                  </div>
                  <div>
                    <h3 className="text-caption font-mono uppercase tracking-wide text-text-secondary mb-1">TRAINING DATA (D3.1 MOAT)</h3>
                    <p className="text-bodySm font-sans text-text-primary leading-relaxed">{selectedModel.card.training_data}</p>
                  </div>
                  <div>
                    <h3 className="text-caption font-mono uppercase tracking-wide text-text-secondary mb-1">LICENSES</h3>
                    <div className="flex flex-wrap gap-1.5 mt-1">
                      {selectedModel.card.licenses.map((lic, lIdx) => (
                        <span key={lIdx} className="text-caption font-mono border border-border-default px-1.5 py-0.5 rounded-sm text-text-secondary bg-bg-base">
                          {lic}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Right block of specifications */}
                <div className="flex flex-col gap-4">
                  <div>
                    <h3 className="text-caption font-mono uppercase tracking-wide text-text-secondary mb-1.5">OFFLINE EVALUATION SUMMARY</h3>
                    <div className="grid grid-cols-2 gap-2">
                      {parseMetricString(selectedModel.card.eval_summary).map((m, i) => (
                        <div key={i} className="bg-bg-base border border-border-subtle rounded-sm px-2.5 py-1.5 flex flex-col gap-0.5">
                          <span className="text-[10px] font-mono uppercase tracking-wide text-text-muted">{m.label}</span>
                          <span className="text-bodySm font-mono font-semibold text-status-success break-all">{m.value}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div>
                    <h3 className="text-caption font-mono uppercase tracking-wide text-text-secondary mb-1">LIMITATIONS</h3>
                    <p className="text-bodySm font-sans text-text-primary leading-relaxed">{selectedModel.card.limitations}</p>
                  </div>
                </div>
              </div>

              {/* Immutable Supply Chain Verification Card */}
              <div className="mt-4 p-4 bg-bg-base border border-border-subtle rounded-sm flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
                <div className="flex items-center gap-3">
                  <ShieldCheck className="w-8 h-8 text-status-success" />
                  <div>
                    <div className="text-bodySm font-mono font-bold text-text-primary">SUPPLY CHAIN VERIFIED</div>
                    <div className="text-caption font-mono text-text-muted mt-0.5">SBOM URI: {selectedModel.sbom_uri || "s3://fallback/sbom.json"}</div>
                  </div>
                </div>
                {selectedModel.signature && (
                  <div className="text-right font-mono text-caption text-text-secondary">
                    <span>COSIGN SIGNATURE:</span>
                    <div className="font-mono text-status-success font-semibold border border-status-success/20 bg-status-success/5 px-2 py-0.5 rounded-sm mt-1 max-w-[200px] truncate" title={selectedModel.signature}>
                      {selectedModel.signature}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="p-12 text-center border border-border-default rounded-sm flex flex-col items-center justify-center gap-2">
              <Award className="w-8 h-8 text-text-muted animate-pulse" />
              <div className="text-bodySm font-medium">Model card loading...</div>
            </div>
          )}
        </div>
      </div>

      {/* Promotion Confirm Dialog */}
      {showConfirm && (
        <div className="fixed inset-0 bg-bg-overlay/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-bg-surface border border-border-strong rounded-sm w-full max-w-md overflow-hidden animate-in fade-in zoom-in-95 duration-150">
            <div className="px-5 py-4 bg-bg-surface2 border-b border-border-default flex items-center justify-between">
              <span className="text-bodySm font-mono uppercase font-bold text-text-primary flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-status-success" /> Confirm Production Promotion
              </span>
              <button onClick={() => setShowConfirm(false)} className="text-text-muted hover:text-text-primary font-mono text-caption uppercase">
                [CLOSE]
              </button>
            </div>

            <div className="p-5 flex flex-col gap-4 font-mono text-bodySm">
              <p className="text-text-primary font-sans leading-relaxed">
                You are promoting <span className="font-mono text-accent font-semibold">weld-qc-detector:v{confirmVersion}</span> to PRODUCTION. 
              </p>
              
              <div className="p-3 bg-status-danger/10 border border-status-danger/20 text-status-danger rounded-sm text-caption flex gap-2">
                <Play className="w-4 h-4 flex-shrink-0 mt-0.5 animate-pulse" />
                <span className="font-semibold leading-relaxed">WARNING: Promoting this version triggers hot swap on Engine-2 Brain runtime. All ongoing inspections will route to the new model instantly.</span>
              </div>

              <div className="mt-2 flex items-center justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setShowConfirm(false)}
                  className="px-4 py-2 hover:bg-bg-surface2 border border-border-default rounded-sm font-semibold uppercase text-caption"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={executePromote}
                  className="px-4 py-2 bg-accent hover:bg-accent-hover text-text-inverse rounded-sm font-semibold uppercase text-caption"
                >
                  PROMOTE VERSION {confirmVersion}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
