import React from "react"
import { cn } from "../utils/cn"

const isRecord = (v: unknown): v is Record<string, unknown> =>
  typeof v === "object" && v !== null && !Array.isArray(v)

const formatPrimitive = (v: unknown): string => {
  if (v === null || v === undefined) return "—"
  if (typeof v === "boolean") return v ? "yes" : "no"
  return String(v)
}

const humanizeKey = (k: string): string =>
  k.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())

const renderValue = (value: unknown): React.ReactNode => {
  if (isRecord(value)) return <KeyValueView data={value} nested />
  if (Array.isArray(value)) {
    if (value.length === 0) return "—"
    const allPrimitive = value.every((v) => !isRecord(v) && !Array.isArray(v))
    if (allPrimitive) return value.map(formatPrimitive).join(", ")
    return (
      <div className="flex flex-col gap-1.5">
        {value.map((v, i) =>
          isRecord(v) ? <KeyValueView key={i} data={v} nested /> : <span key={i}>{formatPrimitive(v)}</span>,
        )}
      </div>
    )
  }
  return formatPrimitive(value)
}

interface KeyValueViewProps {
  data: Record<string, unknown>
  className?: string
  nested?: boolean
}

/** Renders an arbitrary object as a clean label → value list instead of raw JSON. */
export const KeyValueView: React.FC<KeyValueViewProps> = ({ data, className, nested }) => {
  const entries = Object.entries(data).filter(([, v]) => v !== undefined)
  if (entries.length === 0) {
    return <span className="text-text-muted italic">No additional detail</span>
  }
  return (
    <dl
      className={cn(
        "flex flex-col divide-y divide-border-subtle/40",
        nested && "border-l border-border-subtle/60 pl-3",
        className,
      )}
    >
      {entries.map(([key, value]) => (
        <div key={key} className="flex flex-wrap gap-x-4 gap-y-0.5 py-1.5">
          <dt className="text-text-muted uppercase tracking-wide min-w-[120px] shrink-0">{humanizeKey(key)}</dt>
          <dd className="text-text-primary break-all flex-1">{renderValue(value)}</dd>
        </div>
      ))}
    </dl>
  )
}
