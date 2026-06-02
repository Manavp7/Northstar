import React, { useState, useEffect } from "react"
import { SidebarNav, PageId } from "./SidebarNav"
import { CommandBar } from "./CommandBar"
import { useNorthstarStore } from "../store/useNorthstarStore"

interface AppShellProps {
  currentPage: PageId
  setCurrentPage: (p: PageId) => void
  children: React.ReactNode
}

export const AppShell: React.FC<AppShellProps> = ({ currentPage, setCurrentPage, children }) => {
  const [isCollapsed, setIsCollapsed] = useState(false)
  const { checkHealth, refreshAll, mode, tenantId } = useNorthstarStore()

  // Periodically check server health and sync endpoints
  useEffect(() => {
    checkHealth()
    refreshAll()
    const timer = setInterval(() => {
      checkHealth()
      refreshAll()
    }, 5000)
    return () => clearInterval(timer)
  }, [mode, tenantId, checkHealth, refreshAll])

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-bg-base text-text-primary">
      {/* Collapsible Left Navigation Bar */}
      <SidebarNav
        currentPage={currentPage}
        setCurrentPage={setCurrentPage}
        isCollapsed={isCollapsed}
        setIsCollapsed={setIsCollapsed}
      />

      {/* Main Container */}
      <div className="flex flex-col flex-1 h-screen overflow-hidden">
        {/* Top Control Command Bar */}
        <CommandBar />

        {/* Dynamic page render viewport */}
        <div className="flex-1 overflow-y-auto p-8 relative">
          <div className="max-w-[1400px] mx-auto flex flex-col gap-8">
            {children}
          </div>
        </div>
      </div>
    </div>
  )
}
