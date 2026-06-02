import React from "react"
import { cn } from "../utils/cn"
import { 
  Factory, Wrench, Shield, Compass, ChevronLeft, ChevronRight,
  ClipboardList, Database, Award, Milestone, Play, Activity, 
  Settings, BookOpen, Cable, GitBranch, Calculator, ShieldCheck, GraduationCap
} from "lucide-react"

export type PageId =
  | "jobs" | "datasets" | "models" | "connectors"
  | "trace" | "monitor" | "tools" | "knowledge"
  | "audit" | "usage" | "drift" | "compliance" | "roi"
  | "distill" | "sandbox"

interface SidebarNavProps {
  currentPage: PageId
  setCurrentPage: (p: PageId) => void
  isCollapsed: boolean
  setIsCollapsed: (c: boolean) => void
  className?: string
}

export const SidebarNav: React.FC<SidebarNavProps> = ({
  currentPage,
  setCurrentPage,
  isCollapsed,
  setIsCollapsed,
  className,
}) => {
  const groups = [
    {
      title: "Cosmos Factory (E1)",
      icon: <Factory className="w-4 h-4 text-data-synthetic" />,
      items: [
        { id: "connectors", label: "Data Connectors", icon: <Cable className="w-4 h-4" /> },
        { id: "jobs", label: "Pipeline Jobs", icon: <ClipboardList className="w-4 h-4" /> },
        { id: "datasets", label: "Datasets", icon: <Database className="w-4 h-4" /> },
        { id: "models", label: "Model Registry", icon: <Award className="w-4 h-4" /> },
      ],
    },
    {
      title: "Nemotron Brain (E2)",
      icon: <Wrench className="w-4 h-4 text-status-info" />,
      items: [
        { id: "trace", label: "Agent Traces", icon: <Play className="w-4 h-4" /> },
        { id: "monitor", label: "Live Monitor", icon: <Activity className="w-4 h-4" /> },
        { id: "tools", label: "Tool Registry", icon: <Settings className="w-4 h-4" /> },
        { id: "knowledge", label: "RAG Memory", icon: <BookOpen className="w-4 h-4" /> },
      ],
    },
    {
      title: "Distill Factory (E3)",
      icon: <GraduationCap className="w-4 h-4 text-data-uplift" />,
      items: [
        { id: "distill", label: "Distillation / Edge", icon: <GraduationCap className="w-4 h-4" /> },
      ],
    },
    {
      title: "Closed Loop",
      icon: <GitBranch className="w-4 h-4 text-data-uplift" />,
      items: [
        { id: "drift", label: "Drift & Retrain", icon: <GitBranch className="w-4 h-4" /> },
      ],
    },
    {
      title: "Governance",
      icon: <Shield className="w-4 h-4 text-status-neutral" />,
      items: [
        { id: "audit", label: "Audit Ledger", icon: <Shield className="w-4 h-4" /> },
        { id: "compliance", label: "Compliance Center", icon: <ShieldCheck className="w-4 h-4" /> },
        { id: "usage", label: "Usage Billing", icon: <Milestone className="w-4 h-4" /> },
        { id: "roi", label: "ROI Calculator", icon: <Calculator className="w-4 h-4" /> },
      ],
    },
    {
      title: "Playground",
      icon: <Compass className="w-4 h-4 text-status-warn" />,
      items: [
        { id: "sandbox", label: "Weld-QC Demo", icon: <Compass className="w-4 h-4" /> },
      ],
    },
  ]

  return (
    <div
      className={cn(
        "h-screen bg-bg-surface border-r border-border-default flex flex-col justify-between transition-all duration-200",
        isCollapsed ? "w-14" : "w-60",
        className
      )}
    >
      <div className="flex flex-col overflow-y-auto overflow-x-hidden">
        {/* Logo / Header */}
        <div className="h-14 border-b border-border-default flex items-center justify-between px-4">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded-sm bg-accent flex items-center justify-center font-mono font-bold text-text-inverse text-caption">
              NS
            </div>
            {!isCollapsed && (
              <span className="font-mono text-body font-semibold tracking-wider text-text-primary">
                NORTHSTAR
              </span>
            )}
          </div>
          {!isCollapsed && (
            <button
              onClick={() => setIsCollapsed(true)}
              className="p-1 hover:bg-bg-surface2 text-text-muted hover:text-text-primary rounded-sm"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
          )}
        </div>

        {/* Navigation Groups */}
        <div className="mt-4 flex flex-col gap-6">
          {groups.map((grp, gIdx) => (
            <div key={gIdx} className="px-2">
              {!isCollapsed ? (
                <div className="px-2 text-caption font-mono uppercase text-text-muted tracking-wider mb-2 flex items-center gap-1.5">
                  {grp.icon}
                  <span>{grp.title}</span>
                </div>
              ) : (
                <div className="w-full border-t border-border-subtle my-2" />
              )}

              <div className="flex flex-col gap-0.5">
                {grp.items.map((item) => {
                  const isActive = currentPage === item.id
                  return (
                    <button
                      key={item.id}
                      onClick={() => setCurrentPage(item.id as PageId)}
                      title={item.label}
                      className={cn(
                        "w-full flex items-center gap-3 px-3 py-2 rounded-sm text-bodySm font-mono transition-all duration-150",
                        isActive
                          ? "bg-accent/10 border-l-2 border-accent text-accent pl-[10px]"
                          : "text-text-secondary hover:bg-bg-surface2 hover:text-text-primary border-l-2 border-transparent"
                      )}
                    >
                      <span className={cn("flex-shrink-0 w-4 h-4", isActive ? "text-accent" : "text-text-muted")}>
                        {item.icon}
                      </span>
                      {!isCollapsed && <span className="truncate">{item.label}</span>}
                    </button>
                  )
                })}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Collapse toggle at bottom if collapsed */}
      {isCollapsed && (
        <div className="p-3 border-t border-border-default flex items-center justify-center">
          <button
            onClick={() => setIsCollapsed(false)}
            className="p-1.5 hover:bg-bg-surface2 text-text-muted hover:text-text-primary rounded-sm"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      )}
    </div>
  )
}
