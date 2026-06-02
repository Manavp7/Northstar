import React, { useState } from "react"
import { AppShell } from "./components/AppShell"
import { PageId } from "./components/SidebarNav"

// Page components imports
import { JobsPage } from "./pages/JobsPage"
import { DatasetsPage } from "./pages/DatasetsPage"
import { ModelRegistryPage } from "./pages/ModelRegistryPage"
import { ConnectorsPage } from "./pages/ConnectorsPage"
import { AgentTracePage } from "./pages/AgentTracePage"
import { LiveMonitorPage } from "./pages/LiveMonitorPage"
import { ToolsPage } from "./pages/ToolsPage"
import { KnowledgePage } from "./pages/KnowledgePage"
import { AuditPage } from "./pages/AuditPage"
import { UsagePage } from "./pages/UsagePage"
import { DriftPage } from "./pages/DriftPage"
import { CompliancePage } from "./pages/CompliancePage"
import { RoiPage } from "./pages/RoiPage"
import { DistillPage } from "./pages/DistillPage"
import { SandboxPage } from "./pages/SandboxPage"

export const App: React.FC = () => {
  const [currentPage, setCurrentPage] = useState<PageId>("sandbox") // default to Sandbox to give that stunning first impression!

  const renderPage = () => {
    switch (currentPage) {
      case "connectors":
        return <ConnectorsPage />
      case "jobs":
        return <JobsPage />
      case "datasets":
        return <DatasetsPage />
      case "models":
        return <ModelRegistryPage />
      case "trace":
        return <AgentTracePage />
      case "monitor":
        return <LiveMonitorPage />
      case "tools":
        return <ToolsPage />
      case "knowledge":
        return <KnowledgePage />
      case "audit":
        return <AuditPage />
      case "compliance":
        return <CompliancePage />
      case "usage":
        return <UsagePage />
      case "drift":
        return <DriftPage />
      case "distill":
        return <DistillPage />
      case "roi":
        return <RoiPage />
      case "sandbox":
        return <SandboxPage />
      default:
        return <SandboxPage />
    }
  }

  return (
    <AppShell currentPage={currentPage} setCurrentPage={setCurrentPage}>
      {renderPage()}
    </AppShell>
  )
}

export default App
