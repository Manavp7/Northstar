import React, { useState } from "react"
import { useNorthstarStore, DISTILL_PROFILES } from "../store/useNorthstarStore"
import { StatTile } from "../components/StatTile"
import { GaugeThreshold } from "../components/GaugeThreshold"
import { StatusBadge } from "../components/StatusBadge"
import { Boxes, Cpu, Gauge, Loader, Zap, GraduationCap } from "lucide-react"

const PROFILE_BLURB: Record<string, string> = {
  "edge-nano": "Smallest & fastest — MCUs / Jetson Nano",
  "edge-small": "Small footprint, strong retention",
  "edge-balanced": "Near-teacher accuracy, modest speedup",
}

export const DistillPage: React.FC = () => {
  const { models, students, distillReports, runDistillation } = useNorthstarStore()

  // teachers = registered models that aren't themselves edge students
  const teachers = models.filter(m => !m.name.includes("-edge-"))
  const [teacherRef, setTeacherRef] = useState(teachers[0] ? `${teachers[0].name}:${teachers[0].version}` : "")
  const [profile, setProfile] = useState("edge-small")
  const [busy, setBusy] = useState(false)

  const handleRun = async () => {
    if (!teacherRef) return
    setBusy(true)
    await new Promise(r => setTimeout(r, 900))
    await runDistillation(teacherRef, profile)
    setBusy(false)
  }

  const reports = [...distillReports].reverse()

  return (
    <div className="flex flex-col gap-6 animate-in fade-in duration-200">
      <div className="border-b border-border-default pb-4">
        <h1 className="text-h1 font-mono tracking-tight text-text-primary flex items-center gap-2">
          <GraduationCap className="w-5 h-5 text-data-uplift" /> Distillation Factory <span className="text-text-muted text-h3">(Engine #3)</span>
        </h1>
        <p className="text-bodySm text-text-secondary">
          Compress a gated teacher model into a smaller edge "student" for on-device inference. The student only ships
          if it clears the retention gate — the same eval-as-gate discipline, applied to compression.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <StatTile label="TEACHER MODELS" value={teachers.length} unit="gated" icon={<Boxes className="w-4 h-4" />} />
        <StatTile label="EDGE STUDENTS" value={students.length} unit="shipped" icon={<Cpu className="w-4 h-4" />} />
        <StatTile label="DISTILL RUNS" value={distillReports.length} unit="total" icon={<Gauge className="w-4 h-4" />} />
        <StatTile
          label="BEST SPEEDUP"
          value={distillReports.length ? `${Math.max(...distillReports.map(r => r.latency_speedup)).toFixed(1)}x` : "—"}
          unit="latency"
          icon={<Zap className="w-4 h-4 text-status-success" />}
        />
      </div>

      {/* Launcher */}
      <div className="bg-bg-surface border border-border-default rounded-sm p-5">
        <h3 className="text-caption font-mono uppercase tracking-wide text-text-primary border-b border-border-default pb-3 mb-4">
          New distillation
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-4">
          {Object.entries(DISTILL_PROFILES).map(([key, spec]) => (
            <button
              key={key}
              onClick={() => setProfile(key)}
              className={
                "text-left p-3 rounded-sm border transition-all font-mono " +
                (profile === key
                  ? "border-accent bg-accent/10"
                  : "border-border-default bg-bg-surface2 hover:border-border-strong")
              }
            >
              <div className="text-bodySm font-semibold text-text-primary">{key}</div>
              <div className="text-caption text-text-muted mb-2">{PROFILE_BLURB[key]}</div>
              <div className="flex gap-2 text-caption text-text-secondary">
                <span className="px-1.5 py-0.5 rounded-sm bg-bg-base border border-border-subtle">{Math.round(spec.size_ratio * 100)}% size</span>
                <span className="px-1.5 py-0.5 rounded-sm bg-bg-base border border-border-subtle">{spec.target_speedup}x</span>
              </div>
            </button>
          ))}
        </div>
        <div className="flex items-end gap-3">
          <label className="flex flex-col gap-1 flex-1">
            <span className="text-caption font-mono uppercase text-text-muted">Teacher model</span>
            <select
              value={teacherRef}
              onChange={e => setTeacherRef(e.target.value)}
              className="bg-bg-base border border-border-default rounded-sm px-2 py-2 font-mono text-bodySm text-text-primary focus:border-border-focus outline-none"
            >
              {teachers.map(m => (
                <option key={`${m.name}:${m.version}`} value={`${m.name}:${m.version}`}>
                  {m.name}:{m.version} ({m.stage})
                </option>
              ))}
            </select>
          </label>
          <button
            onClick={handleRun}
            disabled={busy || !teacherRef}
            className="bg-accent hover:bg-accent-hover text-text-inverse px-4 py-2 rounded-sm font-mono text-bodySm font-bold flex items-center gap-2 transition-colors disabled:opacity-60"
          >
            {busy ? <><Loader className="w-4 h-4 animate-spin" /> DISTILLING</> : <><GraduationCap className="w-4 h-4" /> DISTILL</>}
          </button>
        </div>
      </div>

      {/* Reports */}
      {reports.length === 0 ? (
        <div className="bg-bg-surface border border-border-subtle rounded-sm p-8 text-center text-text-muted font-mono text-bodySm">
          No distillation runs yet. Pick a teacher + profile and run one.
        </div>
      ) : (
        <div className="flex flex-col gap-4">
          {reports.map(r => (
            <div key={r.id} className="bg-bg-surface border border-border-default rounded-sm p-4">
              <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
                <div className="flex items-center gap-3 font-mono">
                  <span className="text-text-secondary text-bodySm">{r.teacher_ref}</span>
                  <span className="text-text-muted">→</span>
                  <span className="text-data-uplift text-bodySm font-semibold">{r.student_ref}</span>
                  <StatusBadge type="neutral" label={r.profile} />
                  <StatusBadge type={r.passed ? "success" : "danger"} label={r.passed ? "gated · registered" : "gate blocked"} />
                </div>
                <span className="text-caption font-mono text-text-muted">
                  {r.student_params_m}M params (from {r.teacher_params_m}M)
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <GaugeThreshold label="Quality retention" actual={r.retention} threshold={r.min_retention} operator="ge" formatType="percent" />
                <div className="p-4 bg-bg-surface2 border border-border-default rounded-sm flex flex-col justify-center gap-2 font-mono">
                  <div className="flex justify-between text-bodySm"><span className="text-text-secondary">Teacher recall</span><span className="text-text-primary">{(r.teacher_recall * 100).toFixed(1)}%</span></div>
                  <div className="flex justify-between text-bodySm"><span className="text-text-secondary">Student recall</span><span className="text-text-primary">{(r.student_recall * 100).toFixed(1)}%</span></div>
                  <div className="flex justify-between text-bodySm"><span className="text-text-secondary">Size of teacher</span><span className="text-text-primary">{Math.round(r.size_ratio * 100)}%</span></div>
                </div>
                <div className="p-4 bg-bg-surface2 border border-border-default rounded-sm flex flex-col items-center justify-center">
                  <Zap className="w-5 h-5 text-status-success mb-1" />
                  <div className="text-h1 font-mono font-semibold text-text-primary">{r.latency_speedup}x</div>
                  <div className="text-caption font-mono text-text-muted">inference speedup</div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
