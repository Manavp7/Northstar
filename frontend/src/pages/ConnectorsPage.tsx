import React, { useState } from "react"
import { useNorthstarStore } from "../store/useNorthstarStore"
import { StatTile } from "../components/StatTile"
import { StatusBadge } from "../components/StatusBadge"
import {
  Cable, Camera, Cpu, HardDriveDownload, Radio, Loader, CheckCircle2, Plus
} from "lucide-react"

const KIND_META: Record<string, { label: string; icon: React.ReactNode }> = {
  rtsp: { label: "RTSP Camera", icon: <Camera className="w-4 h-4" /> },
  genicam: { label: "GenICam / GigE", icon: <Camera className="w-4 h-4" /> },
  opcua: { label: "PLC · OPC-UA", icon: <Cpu className="w-4 h-4" /> },
  modbus: { label: "PLC · Modbus", icon: <Cpu className="w-4 h-4" /> },
  dicom: { label: "DICOM / PACS", icon: <Radio className="w-4 h-4" /> },
  s3: { label: "Object Batch (S3)", icon: <HardDriveDownload className="w-4 h-4" /> },
  sftp: { label: "SFTP Batch", icon: <HardDriveDownload className="w-4 h-4" /> },
}

const ConnectorCard: React.FC<{ id: string }> = ({ id }) => {
  const { connectors, ingestFromConnector } = useNorthstarStore()
  const conn = connectors.find(c => c.connector_id === id)!
  const [nFrames, setNFrames] = useState(200)
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState<string | null>(null)

  const meta = KIND_META[conn.kind] || { label: conn.kind, icon: <Cable className="w-4 h-4" /> }

  const handleIngest = async () => {
    setBusy(true)
    setDone(null)
    const ds = await ingestFromConnector(conn.connector_id, `${conn.connector_id}-capture`, nFrames)
    setBusy(false)
    setDone(ds.id)
    setTimeout(() => setDone(null), 4000)
  }

  return (
    <div className="bg-bg-surface border border-border-default rounded-sm p-4 flex flex-col gap-3">
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-2.5">
          <span className="text-accent">{meta.icon}</span>
          <div>
            <div className="font-mono text-bodySm font-semibold text-text-primary">{conn.connector_id}</div>
            <div className="text-caption font-mono text-text-muted">{meta.label}</div>
          </div>
        </div>
        <StatusBadge
          type={conn.state === "connected" ? "success" : conn.state === "error" ? "danger" : "neutral"}
          label={conn.state}
        />
      </div>

      <div className="font-mono text-caption text-text-secondary break-all bg-bg-base border border-border-subtle rounded-sm px-2 py-1.5">
        {conn.uri}
      </div>

      <div className="flex items-center gap-2 text-caption font-mono text-text-muted">
        <span className="px-1.5 py-0.5 rounded-sm bg-bg-surface2 border border-border-subtle">{conn.vertical}</span>
        <span className="px-1.5 py-0.5 rounded-sm bg-bg-surface2 border border-border-subtle uppercase">{conn.backend}</span>
        <span className="px-1.5 py-0.5 rounded-sm bg-bg-surface2 border border-border-subtle">{conn.category}</span>
      </div>

      {conn.category === "frame" ? (
        <div className="mt-1 border-t border-border-subtle pt-3 flex items-end gap-2">
          <label className="flex flex-col gap-1 flex-1">
            <span className="text-caption font-mono uppercase text-text-muted">Frames to pull</span>
            <input
              type="number"
              min={1}
              value={nFrames}
              onChange={e => setNFrames(Math.max(1, parseInt(e.target.value) || 1))}
              className="bg-bg-base border border-border-default rounded-sm px-2 py-1.5 font-mono text-bodySm text-text-primary focus:border-border-focus outline-none"
            />
          </label>
          <button
            onClick={handleIngest}
            disabled={busy}
            className="bg-accent hover:bg-accent-hover text-text-inverse px-3 py-1.5 rounded-sm font-mono text-bodySm font-bold flex items-center gap-1.5 transition-colors disabled:opacity-60"
          >
            {busy ? <><Loader className="w-3.5 h-3.5 animate-spin" /> PULLING</> : <><HardDriveDownload className="w-3.5 h-3.5" /> INGEST</>}
          </button>
        </div>
      ) : (
        <div className="mt-1 border-t border-border-subtle pt-3">
          <div className="text-caption font-mono uppercase text-text-muted mb-1.5">Line signal (latest)</div>
          <div className="grid grid-cols-3 gap-2 font-mono text-caption">
            <div className="bg-bg-base border border-border-subtle rounded-sm px-2 py-1.5">
              <div className="text-text-muted">STATE</div>
              <div className="text-status-success font-semibold">RUNNING</div>
            </div>
            <div className="bg-bg-base border border-border-subtle rounded-sm px-2 py-1.5">
              <div className="text-text-muted">SPEED</div>
              <div className="text-text-primary font-semibold">1.05 m/m</div>
            </div>
            <div className="bg-bg-base border border-border-subtle rounded-sm px-2 py-1.5">
              <div className="text-text-muted">TORQUE</div>
              <div className="text-text-primary font-semibold">48.9 Nm</div>
            </div>
          </div>
        </div>
      )}

      {done && (
        <div className="flex items-center gap-1.5 text-caption font-mono text-status-success animate-in fade-in">
          <CheckCircle2 className="w-3.5 h-3.5" /> curated into seed dataset <span className="text-data-synthetic">{done}</span>
        </div>
      )}
    </div>
  )
}

export const ConnectorsPage: React.FC = () => {
  const { connectors } = useNorthstarStore()

  const frameCount = connectors.filter(c => c.category === "frame").length
  const signalCount = connectors.filter(c => c.category === "signal").length
  const connected = connectors.filter(c => c.state === "connected").length

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      <div className="flex items-center justify-between border-b border-border-default pb-4">
        <div>
          <h1 className="text-h1 font-mono tracking-tight text-text-primary">Data Connectors</h1>
          <p className="text-bodySm text-text-secondary">
            First-class adapters that pull real-world signals into the Factory — cameras, PLCs, PACS, and batch drops.
            Frame sources curate straight into seed datasets; signal sources feed the Brain line context.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatTile label="REGISTERED CONNECTORS" value={connectors.length} unit="total" icon={<Cable className="w-4 h-4" />} />
        <StatTile label="FRAME SOURCES" value={frameCount} unit="vision/batch" icon={<Camera className="w-4 h-4" />} />
        <StatTile label="SIGNAL SOURCES" value={signalCount} unit="PLC/SCADA" icon={<Cpu className="w-4 h-4" />} />
        <StatTile label="CONNECTED" value={`${connected}/${connectors.length}`} unit="online" icon={<CheckCircle2 className="w-4 h-4 text-status-success" />} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {connectors.map(c => (
          <ConnectorCard key={c.connector_id} id={c.connector_id} />
        ))}
      </div>

      <div className="bg-bg-surface border border-border-subtle rounded-sm p-4 flex items-center gap-3 text-text-muted">
        <Plus className="w-4 h-4" />
        <span className="text-caption font-mono">
          Site-specific connectors are registered at install time (POST <span className="text-text-secondary">/connectors</span>).
          In mock mode each source is a deterministic pump; flip <span className="text-text-secondary">NORTHSTAR_MODE=real</span> to bind to live devices.
        </span>
      </div>
    </div>
  )
}
