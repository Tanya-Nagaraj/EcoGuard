import React, { useEffect, useState } from 'react'
import { api } from './api/client'
import Sidebar from './components/Sidebar'
import DashboardView from './components/DashboardView'
import NewProjectView from './components/NewProjectView'
import BaselineAnalysisView from './components/BaselineAnalysisView'
import RiskPredictionView from './components/RiskPredictionView'
import SatelliteMonitoringView from './components/SatelliteMonitoringView'
import RouteOptimizationView from './components/RouteOptimizationView'
import { ClimateSimulationView, BiodiversityView } from './components/ClimateBiodiversityViews'
import {
  RecommendationsView,
  DigitalTwinView,
  AssistantView,
  ReportsView,
  SettingsView,
} from './components/AdvancedModulesViews'

export default function App() {
  const [activeSection, setActiveSection] = useState('dashboard')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [dashboard, setDashboard] = useState(null)
  const [systemHealth, setSystemHealth] = useState(null)
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [projectDetail, setProjectDetail] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadDashboard = async (preferredProjectId = null) => {
    setLoading(true)
    setError('')
    try {
      const [dash, health] = await Promise.all([api.dashboard(), api.health()])
      setDashboard(dash)
      setSystemHealth(health)
      const firstId = preferredProjectId || selectedProjectId || dash.projects?.[0]?.id
      if (firstId) {
        setSelectedProjectId(firstId)
        const detail = await api.getProject(firstId)
        setProjectDetail(detail)
      }
    } catch (err) {
      setError(err.message || 'Could not reach EcoGuard AI FastAPI backend.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadDashboard()
  }, [])

  const handleSelectProject = async (pid) => {
    setSelectedProjectId(pid)
    try {
      const detail = await api.getProject(pid)
      setProjectDetail(detail)
    } catch (err) {
      setError(err.message)
    }
  }

  const handleProjectCreated = async (createdResult) => {
    const newId = createdResult?.project?.id
    await loadDashboard(newId)
    setActiveSection('baseline')
  }

  const isDemo =
    projectDetail?.analysis?.is_demonstration_data ??
    !systemHealth?.satellite?.gee_connected

  const renderSection = () => {
    if (loading && !dashboard) {
      return (
        <div className="p-12 text-center text-sm text-eco-800 font-medium">
          Loading EcoGuard AI environmental models and spatial workspace...
        </div>
      )
    }
    if (error && !dashboard) {
      return (
        <div className="p-6 rounded-xl bg-red-50 border border-red-200 text-sm text-red-800 space-y-2">
          <div className="font-bold">Backend Connection Error</div>
          <div>{error}</div>
          <button
            onClick={() => loadDashboard()}
            className="px-3 py-1.5 bg-red-700 text-white rounded-md text-xs font-semibold"
          >
            Retry Connection
          </button>
        </div>
      )
    }

    switch (activeSection) {
      case 'dashboard':
        return (
          <DashboardView
            dashboard={dashboard}
            onSelectProject={handleSelectProject}
            onNavigate={setActiveSection}
          />
        )
      case 'new-project':
        return <NewProjectView onProjectCreated={handleProjectCreated} />
      case 'baseline':
        return <BaselineAnalysisView projectDetail={projectDetail} />
      case 'risk':
        return <RiskPredictionView projectDetail={projectDetail} />
      case 'satellite':
        return <SatelliteMonitoringView projectDetail={projectDetail} />
      case 'routes':
        return (
          <RouteOptimizationView
            projectDetail={projectDetail}
            onRoutesUpdated={(routes) =>
              setProjectDetail((prev) => (prev ? { ...prev, routes } : prev))
            }
          />
        )
      case 'climate':
        return <ClimateSimulationView projectDetail={projectDetail} />
      case 'biodiversity':
        return <BiodiversityView projectDetail={projectDetail} />
      case 'recommendations':
        return <RecommendationsView projectDetail={projectDetail} />
      case 'digital-twin':
        return <DigitalTwinView projectDetail={projectDetail} />
      case 'assistant':
        return <AssistantView projectDetail={projectDetail} />
      case 'reports':
        return <ReportsView projectDetail={projectDetail} />
      case 'settings':
        return <SettingsView systemHealth={systemHealth} onRefresh={() => loadDashboard()} />
      default:
        return null
    }
  }

  return (
    <div className="min-h-screen flex bg-slate-50">
      <Sidebar
        activeSection={activeSection}
        onSelectSection={setActiveSection}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="sticky top-0 z-20 bg-white border-b border-emerald-100 px-4 lg:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden px-2.5 py-1.5 rounded-lg border border-emerald-200 text-eco-900 text-sm font-semibold"
            >
              ☰ Menu
            </button>
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-slate-500">Active Project:</span>
              <select
                value={selectedProjectId}
                onChange={(e) => handleSelectProject(e.target.value)}
                className="rounded-lg border border-emerald-200 bg-emerald-50/50 px-3 py-1.5 text-xs font-bold text-eco-950 max-w-xs sm:max-w-md"
              >
                {(dashboard?.projects || []).map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({p.overall_risk} Risk)
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex items-center gap-2.5 text-xs">
            <span
              className={`px-2.5 py-1 rounded-full font-semibold border ${
                isDemo
                  ? 'bg-amber-50 text-amber-900 border-amber-200'
                  : 'bg-emerald-50 text-eco-800 border-emerald-200'
              }`}
            >
              {isDemo ? 'Demonstration Mode (Sample Datasets)' : 'Live Satellite Mode'}
            </span>
            {selectedProjectId && (
              <a
                href={api.pdfUrl(selectedProjectId)}
                target="_blank"
                rel="noreferrer"
                className="hidden sm:inline-block px-3 py-1.5 rounded-lg bg-eco-700 hover:bg-eco-800 text-white font-semibold"
              >
                Export PDF
              </a>
            )}
          </div>
        </header>

        {/* Main Content */}
        <main className="flex-1 p-4 lg:p-6 max-w-7xl w-full mx-auto">
          {renderSection()}
        </main>
      </div>
    </div>
  )
}
