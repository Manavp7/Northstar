import React, { useState } from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { Database, Plus, Filter, Info, ShieldCheck } from "lucide-react"
import { StatusBadge } from "../components/StatusBadge"

export const DatasetsPage: React.FC = () => {
  const { datasets, createSeedDataset } = useNorthstarStore()
  const [showModal, setShowModal] = useState(false)
  const [name, setName] = useState("")
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [selectedDatasetId, setSelectedDatasetId] = useState<string | null>(null)

  const selectedDataset = datasets.find(d => d.id === (selectedDatasetId || datasets[0]?.id))

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!name.trim()) return

    setIsSubmitting(true)
    // Create random seeds mock samples for the ingested dataset
    const sampleDefects = [false, true, false, false, true, false, false, true, false, false]
    const samples = sampleDefects.map((defect, idx) => ({
      uri: `s3://northstar/acme-weld/real/seed_${idx}.png`,
      defect
    }))

    await createSeedDataset(name, samples)
    setIsSubmitting(false)
    setShowModal(false)
    setName("")
  }

  return (
    <div className="flex flex-col gap-6">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-h1 font-mono tracking-tight text-text-primary">Dataset Registry</h1>
          <p className="text-bodySm text-text-secondary font-sans">Inspect curated real seed sets, mixed synthesized pipelines, and annotated spatial bounding categories.</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="bg-accent hover:bg-accent-hover text-text-inverse px-3 py-1.5 rounded-sm font-mono text-bodySm font-semibold flex items-center gap-1.5 transition-colors"
        >
          <Plus className="w-4 h-4" /> CURATE NEW SEED SET
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Datasets List Panel */}
        <div className="lg:col-span-1 flex flex-col gap-4">
          <div className="bg-bg-surface border border-border-default rounded-sm overflow-hidden">
            <div className="px-4 py-3 bg-bg-surface2 border-b border-border-default flex items-center gap-2">
              <Database className="w-4 h-4 text-accent" />
              <span className="text-caption font-mono uppercase font-bold">Curated Inventories</span>
            </div>

            <div className="divide-y divide-border-subtle max-h-[600px] overflow-y-auto">
              {datasets.map(ds => {
                const isSelected = ds.id === (selectedDatasetId || datasets[0]?.id)
                return (
                  <button
                    key={ds.id}
                    onClick={() => setSelectedDatasetId(ds.id)}
                    className={`w-full text-left p-4 hover:bg-bg-surface2/40 transition-colors flex flex-col gap-2 ${
                      isSelected ? "bg-bg-surface2/60 border-l-2 border-accent pl-[14px]" : "border-l-2 border-transparent"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-bodySm font-mono font-bold text-text-primary truncate max-w-[150px]">{ds.name}</span>
                      <StatusBadge type={ds.kind === "real" ? "success" : "info"} label={ds.kind} />
                    </div>
                    <div className="flex items-center justify-between text-caption font-mono text-text-secondary">
                      <span>VERSION: v{ds.version}</span>
                      <span>TOTAL: {ds.stats.total} samples</span>
                    </div>
                  </button>
                )
              })}
            </div>
          </div>
        </div>

        {/* Right Dataset Detail Panel */}
        <div className="lg:col-span-2 flex flex-col gap-6">
          {selectedDataset ? (
            <div className="bg-bg-surface border border-border-default rounded-sm p-6 flex flex-col gap-6">
              {/* Dataset general metadata */}
              <div className="flex items-center justify-between border-b border-border-default pb-4">
                <div>
                  <h2 className="text-h2 font-mono text-text-primary">{selectedDataset.name}</h2>
                  <div className="flex items-center gap-4 text-caption font-mono text-text-secondary mt-1">
                    <span>ID: {selectedDataset.id}</span>
                    <span>•</span>
                    <span>VERTICAL: {selectedDataset.vertical.toUpperCase()}</span>
                    <span>•</span>
                    <span>CREATED: {new Date(selectedDataset.created_at).toLocaleDateString()}</span>
                  </div>
                </div>
                <span className="text-caption font-mono px-2 py-1 border border-border-default bg-bg-surface2 rounded-sm text-text-secondary">
                  VERSION v{selectedDataset.version}
                </span>
              </div>

              {/* Class counts breakdown */}
              <div>
                <h3 className="text-caption font-mono uppercase tracking-wide text-text-secondary mb-3">Annotated Class Balance</h3>
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-4 bg-bg-base border border-border-subtle rounded-sm">
                    <div className="text-caption font-mono text-text-secondary">NOMINAL IMAGES (PASS)</div>
                    <div className="text-h2 font-mono font-bold text-status-success mt-1">
                      {selectedDataset.stats.class_counts.nominal || 0}
                    </div>
                  </div>
                  <div className="p-4 bg-bg-base border border-border-subtle rounded-sm">
                    <div className="text-caption font-mono text-text-secondary">DEFECTIVE IMAGES (FAIL)</div>
                    <div className="text-h2 font-mono font-bold text-status-danger mt-1">
                      {selectedDataset.stats.class_counts.defect || 0}
                    </div>
                  </div>
                </div>
              </div>

              {/* Sample Virtual Grid Visualizer */}
              <div>
                <div className="flex items-center justify-between mb-3 text-caption font-mono text-text-secondary uppercase tracking-wide">
                  <span>Sample Grid Visualizer</span>
                  <span className="flex items-center gap-1"><Filter className="w-3.5 h-3.5" /> Filter Pass/Fail</span>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                  {/* Nominal Weld Frame Card */}
                  <div className="bg-bg-base border border-border-subtle rounded-sm overflow-hidden flex flex-col">
                    <div className="h-28 bg-bg-surface3 border-b border-border-subtle relative flex items-center justify-center overflow-hidden">
                      {/* Generative weld shader vector fallback */}
                      <svg className="absolute inset-0 w-full h-full opacity-35" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
                        <path d="M 0 50 Q 25 35, 50 50 T 100 50 L 100 100 L 0 100 Z" fill="#2A323C" />
                        <path d="M 0 50 Q 25 35, 50 50 T 100 50" fill="none" stroke="#60A5FA" strokeWidth="2" />
                      </svg>
                      <span className="text-status-success font-mono font-bold text-caption tracking-wider border border-status-success/20 bg-status-success/5 px-1.5 py-0.5 rounded-sm z-10">
                        NOMINAL PASS
                      </span>
                    </div>
                    <div className="p-2.5 flex flex-col gap-1 text-caption font-mono">
                      <div className="font-semibold text-text-primary truncate">nominal_frame_01.png</div>
                      <div className="text-text-muted truncate">source: {selectedDataset.kind === "real" ? "real (human-cap)" : "synthetic (cosmos-gen)"}</div>
                    </div>
                  </div>

                  {/* Porosity Defect Frame Card */}
                  <div className="bg-bg-base border border-border-subtle rounded-sm overflow-hidden flex flex-col">
                    <div className="h-28 bg-bg-surface3 border-b border-border-subtle relative flex items-center justify-center overflow-hidden">
                      <svg className="absolute inset-0 w-full h-full opacity-35" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
                        <path d="M 0 50 Q 25 35, 50 50 T 100 50 L 100 100 L 0 100 Z" fill="#2A323C" />
                        <path d="M 0 50 Q 25 35, 50 50 T 100 50" fill="none" stroke="#EF4444" strokeWidth="2" />
                        <circle cx="50" cy="45" r="3" fill="#EF4444" className="animate-pulse" />
                        <circle cx="55" cy="48" r="1.5" fill="#EF4444" />
                        <circle cx="45" cy="42" r="2" fill="#EF4444" />
                      </svg>
                      <span className="text-status-danger font-mono font-bold text-caption tracking-wider border border-status-danger/20 bg-status-danger/5 px-1.5 py-0.5 rounded-sm z-10 animate-pulse">
                        POROSITY FAIL
                      </span>
                    </div>
                    <div className="p-2.5 flex flex-col gap-1 text-caption font-mono">
                      <div className="font-semibold text-text-primary truncate">defect_porosity_07.png</div>
                      <div className="text-text-muted truncate">source: {selectedDataset.kind === "real" ? "real (human-cap)" : "synthetic (cosmos-gen)"}</div>
                    </div>
                  </div>

                  {/* Slag Defect Frame Card */}
                  <div className="bg-bg-base border border-border-subtle rounded-sm overflow-hidden flex flex-col">
                    <div className="h-28 bg-bg-surface3 border-b border-border-subtle relative flex items-center justify-center overflow-hidden">
                      <svg className="absolute inset-0 w-full h-full opacity-35" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
                        <path d="M 0 50 Q 25 35, 50 50 T 100 50 L 100 100 L 0 100 Z" fill="#2A323C" />
                        <path d="M 0 50 Q 25 35, 50 50 T 100 50" fill="none" stroke="#EF4444" strokeWidth="2" />
                        <rect x="42" y="42" width="16" height="8" rx="1" fill="#EF4444" />
                      </svg>
                      <span className="text-status-danger font-mono font-bold text-caption tracking-wider border border-status-danger/20 bg-status-danger/5 px-1.5 py-0.5 rounded-sm z-10">
                        SLAG INCLUSION
                      </span>
                    </div>
                    <div className="p-2.5 flex flex-col gap-1 text-caption font-mono">
                      <div className="font-semibold text-text-primary truncate">defect_slag_14.png</div>
                      <div className="text-text-muted truncate">source: {selectedDataset.kind === "real" ? "real (human-cap)" : "synthetic (cosmos-gen)"}</div>
                    </div>
                  </div>

                  {/* Synthetic Varied Frame Card */}
                  <div className="bg-bg-base border border-border-subtle rounded-sm overflow-hidden flex flex-col">
                    <div className="h-28 bg-bg-surface3 border-b border-border-subtle relative flex items-center justify-center overflow-hidden">
                      <svg className="absolute inset-0 w-full h-full opacity-35" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
                        <rect width="100" height="100" fill="#1A1F26" />
                        <path d="M 0 50 Q 25 45, 50 50 T 100 50" fill="none" stroke="#60A5FA" strokeWidth="1.5" />
                      </svg>
                      <span className="text-data-synthetic font-mono font-bold text-caption tracking-wider border border-border-strong bg-purple-500/10 px-1.5 py-0.5 rounded-sm z-10">
                        SYNTH_VARIATION
                      </span>
                    </div>
                    <div className="p-2.5 flex flex-col gap-1 text-caption font-mono">
                      <div className="font-semibold text-text-primary truncate">cosmos_synth_x12a.png</div>
                      <div className="text-text-muted truncate">seed: 10427 (cosmos-2.5)</div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Data quality / policy check */}
              <div className="p-4 bg-bg-base border border-border-subtle rounded-sm flex items-center gap-3">
                <ShieldCheck className="w-5 h-5 text-status-success flex-shrink-0" />
                <div className="text-caption font-mono text-text-secondary">
                  <span className="font-semibold text-text-primary">ISOLATION POLICY:</span> Multi-tenant schemas are enforced at the DB row and bucket namespace layers. Cross-tenant queries are structurally prevented.
                </div>
              </div>
            </div>
          ) : (
            <div className="p-12 text-center border border-border-default rounded-sm flex flex-col items-center justify-center gap-2">
              <Database className="w-8 h-8 text-text-muted animate-pulse" />
              <div className="text-bodySm font-medium">Curated inventories loading...</div>
            </div>
          )}
        </div>
      </div>

      {/* New Seed Set Modal Dialog */}
      {showModal && (
        <div className="fixed inset-0 bg-bg-overlay/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-bg-surface border border-border-strong rounded-sm w-full max-w-md overflow-hidden animate-in fade-in zoom-in-95 duration-150">
            <div className="px-5 py-4 bg-bg-surface2 border-b border-border-default flex items-center justify-between">
              <span className="text-bodySm font-mono uppercase font-bold text-text-primary flex items-center gap-2">
                <Database className="w-4 h-4 text-status-success" /> Curate New Real Seed Set
              </span>
              <button onClick={() => setShowModal(false)} className="text-text-muted hover:text-text-primary font-mono text-caption uppercase">
                [CLOSE]
              </button>
            </div>

            <form onSubmit={handleCreate} className="p-5 flex flex-col gap-4 font-mono text-bodySm">
              <div className="flex flex-col gap-1.5">
                <label className="text-caption text-text-secondary uppercase">DATASET REFERENCE NAME:</label>
                <input
                  type="text"
                  value={name}
                  onChange={e => setName(e.target.value)}
                  placeholder="e.g. weld-porosity-primary-seed"
                  className="bg-bg-base border border-border-default text-text-primary px-3 py-2 rounded-sm focus:border-accent outline-none"
                  required
                />
              </div>

              <div className="p-3 bg-bg-base border border-border-subtle rounded-sm text-caption text-text-secondary flex gap-2">
                <Info className="w-5 h-5 text-status-info flex-shrink-0" />
                <span>Curating a seed set initializes a baseline database schema, enabling Cosmos world simulation logic. Perfect for feeding raw defect frames on day-1.</span>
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
                  Curate
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
