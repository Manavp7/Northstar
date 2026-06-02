import React, { useState } from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { ClipboardList, Plus, Play, Loader, ShieldCheck, ShieldAlert, Cpu } from "lucide-react"
import { StatusBadge } from "../components/StatusBadge"
import { cn } from "../utils/cn"

export const JobsPage: React.FC = () => {
  const { jobs, datasets, submitJob, mode } = useNorthstarStore()
  const [showModal, setShowModal] = useState(false)
  const [selectedSeed, setSelectedSeed] = useState("")
  const [nSamples, setNSamples] = useState(1000)
  const [quality, setQuality] = useState("2b")
  const [isSubmitting, setIsSubmitting] = useState(false)

  const seedDatasets = datasets.filter(d => d.kind === "real")

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedSeed) return
    
    setIsSubmitting(true)
    await submitJob(selectedSeed, nSamples, quality)
    setIsSubmitting(false)
    setShowModal(false)
    setSelectedSeed("")
    setNSamples(1000)
    setQuality("2b")
  }

  return (
    <div className="flex flex-col gap-6">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-h1 font-mono tracking-tight text-text-primary">Pipeline Jobs</h1>
          <p className="text-bodySm text-text-secondary">Orchestrate world foundation synthetic generations (Cosmos Predict) and sim-to-real randomizations.</p>
        </div>
        <button
          onClick={() => {
            if (seedDatasets.length > 0) {
              setSelectedSeed(seedDatasets[0].id)
            }
            setShowModal(true)
          }}
          className="bg-accent hover:bg-accent-hover text-text-inverse px-3 py-1.5 rounded-sm font-mono text-bodySm font-semibold flex items-center gap-1.5 transition-colors"
        >
          <Plus className="w-4 h-4" /> NEW PIPELINE JOB
        </button>
      </div>

      {/* Grid Summary Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="p-4 bg-bg-surface border border-border-default rounded-sm">
          <div className="text-caption font-mono text-text-secondary uppercase">TOTAL RUNS</div>
          <div className="text-h2 font-mono font-bold mt-1">{jobs.length}</div>
        </div>
        <div className="p-4 bg-bg-surface border border-border-default rounded-sm">
          <div className="text-caption font-mono text-text-secondary uppercase">RUNNING</div>
          <div className="text-h2 font-mono font-bold mt-1 text-accent">
            {jobs.filter(j => j.status === "running").length}
          </div>
        </div>
        <div className="p-4 bg-bg-surface border border-border-default rounded-sm">
          <div className="text-caption font-mono text-text-secondary uppercase">COMPLETED</div>
          <div className="text-h2 font-mono font-bold mt-1 text-status-success">
            {jobs.filter(j => j.status === "succeeded").length}
          </div>
        </div>
        <div className="p-4 bg-bg-surface border border-border-default rounded-sm">
          <div className="text-caption font-mono text-text-secondary uppercase">ENGINE RATIO</div>
          <div className="text-h2 font-mono font-bold mt-1 flex items-center gap-1">
            <Cpu className="w-5 h-5 text-status-success" />
            <span className="text-caption font-mono text-text-secondary uppercase">MODE={mode.toUpperCase()}</span>
          </div>
        </div>
      </div>

      {/* Jobs list table */}
      <div className="bg-bg-surface border border-border-default rounded-sm overflow-hidden">
        <div className="px-4 py-3 bg-bg-surface2 border-b border-border-default flex items-center gap-2">
          <ClipboardList className="w-4 h-4 text-accent" />
          <span className="text-caption font-mono uppercase font-semibold text-text-primary">Pipeline Run History</span>
        </div>

        {jobs.length === 0 ? (
          <div className="p-12 text-center flex flex-col items-center justify-center gap-2">
            <ClipboardList className="w-8 h-8 text-text-muted" />
            <div className="text-bodySm font-medium text-text-primary">No pipeline jobs run in this tenant.</div>
            <p className="text-caption text-text-secondary">Register a real seed dataset, then click "New Pipeline Job" to generate synthetic variations.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left font-mono text-caption">
              <thead>
                <tr className="border-b border-border-default bg-bg-surface3 text-text-secondary uppercase select-none">
                  <th className="px-4 py-2">ID</th>
                  <th className="px-4 py-2">Status</th>
                  <th className="px-4 py-2">Progress</th>
                  <th className="px-4 py-2">Target Samples</th>
                  <th className="px-4 py-2">Quality</th>
                  <th className="px-4 py-2">Killed/Kept</th>
                  <th className="px-4 py-2">Output Version</th>
                  <th className="px-4 py-2">Initiated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-subtle">
                {jobs.map(job => (
                  <tr key={job.id} className="hover:bg-bg-surface2/35">
                    <td className="px-4 py-3 font-semibold text-text-primary">{job.id}</td>
                    <td className="px-4 py-3">
                      <StatusBadge 
                        type={job.status === "succeeded" ? "success" : (job.status === "failed" ? "danger" : (job.status === "running" ? "info" : "neutral"))} 
                        label={job.status} 
                        icon={job.status === "running" ? <Loader className="w-3 h-3 animate-spin" /> : undefined}
                      />
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2 max-w-[120px]">
                        <div className="flex-1 bg-bg-base h-1 border border-border-subtle rounded-pill overflow-hidden">
                          <div className="bg-accent h-full transition-all duration-300" style={{ width: `${job.progress * 100}%` }} />
                        </div>
                        <span className="text-[11px] font-semibold">{(job.progress * 100).toFixed(0)}%</span>
                      </div>
                    </td>
                    <td className="px-4 py-3">{job.n_samples}</td>
                    <td className="px-4 py-3 text-data-synthetic uppercase font-semibold">{job.quality}</td>
                    <td className="px-4 py-3">
                      {job.status === "succeeded" ? (
                        <span className="text-status-success">
                          {job.produced} kept <span className="text-text-muted">/ {job.rejected} pruned</span>
                        </span>
                      ) : "-"}
                    </td>
                    <td className="px-4 py-3 text-status-success font-semibold">
                      {job.output_dataset_id ? (
                        <span className="bg-status-success/5 border border-status-success/20 px-1 rounded-sm">
                          {job.output_dataset_id}
                        </span>
                      ) : "-"}
                    </td>
                    <td className="px-4 py-3 text-text-secondary">{new Date(job.created_at).toLocaleTimeString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* New Job Modal Dialog */}
      {showModal && (
        <div className="fixed inset-0 bg-bg-overlay/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-bg-surface border border-border-strong rounded-sm w-full max-w-md overflow-hidden animate-in fade-in zoom-in-95 duration-150">
            <div className="px-5 py-4 bg-bg-surface2 border-b border-border-default flex items-center justify-between">
              <span className="text-bodySm font-mono uppercase font-bold text-text-primary flex items-center gap-2">
                <Play className="w-4 h-4 text-status-success" /> Initiate Cosmos Augmentation
              </span>
              <button onClick={() => setShowModal(false)} className="text-text-muted hover:text-text-primary font-mono text-caption uppercase">
                [CLOSE]
              </button>
            </div>

            <form onSubmit={handleSubmit} className="p-5 flex flex-col gap-4 font-mono text-bodySm">
              {seedDatasets.length === 0 ? (
                <div className="p-4 bg-status-danger/10 border border-status-danger/20 text-status-danger rounded-sm text-center">
                  <ShieldAlert className="w-6 h-6 mx-auto mb-2" />
                  No Seed Dataset loaded yet. Please ingest a real seed dataset first.
                </div>
              ) : (
                <>
                  <div className="flex flex-col gap-1.5">
                    <label className="text-caption text-text-secondary uppercase">SEED REAL DATASET:</label>
                    <select
                      value={selectedSeed}
                      onChange={e => setSelectedSeed(e.target.value)}
                      className="bg-bg-base border border-border-default text-text-primary px-3 py-2 rounded-sm focus:border-accent outline-none cursor-pointer"
                    >
                      {seedDatasets.map(d => (
                        <option key={d.id} value={d.id}>{d.name} (v{d.version})</option>
                      ))}
                    </select>
                  </div>

                  <div className="flex flex-col gap-1.5">
                    <label className="text-caption text-text-secondary uppercase">AUGMENTATION SAMPLE COUNT (FID TARGET):</label>
                    <input
                      type="number"
                      value={nSamples}
                      onChange={e => setNSamples(parseInt(e.target.value))}
                      min="100"
                      max="10000"
                      className="bg-bg-base border border-border-default text-text-primary px-3 py-2 rounded-sm focus:border-accent outline-none"
                    />
                  </div>

                  <div className="flex flex-col gap-1.5">
                    <label className="text-caption text-text-secondary uppercase">COSMOS PREDICT WEIGHTS TIER (D3.1):</label>
                    <div className="grid grid-cols-2 gap-2">
                      <button
                        type="button"
                        onClick={() => setQuality("2b")}
                        className={cn(
                          "py-2 border text-caption uppercase font-semibold rounded-sm",
                          quality === "2b" ? "bg-accent/10 border-accent text-accent" : "border-border-default hover:bg-bg-surface2"
                        )}
                      >
                        Cosmos-Predict 2b (FAST)
                      </button>
                      <button
                        type="button"
                        onClick={() => setQuality("14b")}
                        className={cn(
                          "py-2 border text-caption uppercase font-semibold rounded-sm",
                          quality === "14b" ? "bg-accent/10 border-accent text-accent" : "border-border-default hover:bg-bg-surface2"
                        )}
                      >
                        Cosmos-Predict 14b (FINAL)
                      </button>
                    </div>
                  </div>

                  <div className="p-3 bg-bg-base border border-border-subtle rounded-sm text-caption text-text-secondary flex gap-2">
                    <ShieldCheck className="w-5 h-5 text-status-success flex-shrink-0" />
                    <span>This pipeline runs Cosmo-Reason-2 critique auto-pruning. Samples scoring below the 0.70 plausibility floor will be dropped.</span>
                  </div>

                  <div className="mt-2 flex items-center justify-end gap-3">
                    <button
                      type="button"
                      onClick={() => setShowModal(false)}
                      className="px-4 py-2 hover:bg-bg-surface2 border border-border-default rounded-sm font-semibold uppercase text-caption"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      disabled={isSubmitting}
                      className="px-4 py-2 bg-accent hover:bg-accent-hover text-text-inverse rounded-sm font-semibold uppercase text-caption flex items-center gap-1.5"
                    >
                      {isSubmitting ? <Loader className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
                      EXECUTE PIPELINE
                    </button>
                  </div>
                </>
              )}
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
