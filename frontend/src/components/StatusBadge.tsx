import React from "react"
import { cn } from "../utils/cn"

export type BadgeType = "success" | "warn" | "danger" | "info" | "neutral"

interface StatusBadgeProps {
  type: BadgeType
  label: string
  icon?: React.ReactNode
  className?: string
}

const colorMap: Record<BadgeType, string> = {
  success: "bg-status-success/10 text-status-success border-status-success/20",
  warn: "bg-status-warn/10 text-status-warn border-status-warn/20",
  danger: "bg-status-danger/10 text-status-danger border-status-danger/20",
  info: "bg-status-info/10 text-status-info border-status-info/20",
  neutral: "bg-status-neutral/10 text-text-secondary border-border-default",
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ type, label, icon, className }) => {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 px-2 py-0.5 rounded-sm text-caption font-mono uppercase tracking-wide border",
        colorMap[type],
        className
      )}
    >
      {icon && <span className="w-3 h-3 flex items-center justify-center">{icon}</span>}
      {label}
    </span>
  )
}
