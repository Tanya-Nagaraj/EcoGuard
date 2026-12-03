import React, { useEffect, useState } from 'react'
import { api } from './api/client'
import Sidebar from './components/Sidebar'
import CorridorMapPage from './components/CorridorMapPage'
import CausalDidPage from './components/CausalDidPage'
import HarmonizerPage from './components/HarmonizerPage'
import ClimatePdfPage from './components/ClimatePdfPage'
import ValidationPage from './components/ValidationPage'

export default function App() {
  const [activeSection, setActiveSection] = useState('corridor-map')
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const [alignmentId, setAlignmentId] = useState('A')
  const [climateScenario, setClimateScenario] = useState('normal')
  const [mitigations, setMitigations] = useState({
    permeable_shoulders: false,
    drainage_viaducts: false,
    green_buffers: false,
  })

  const [overview, setOverview] = useState(null)
  const [simResult, setSimResult] = useState(null)
  const [didData, setDidData] = useState(null)
  const [harmonizer, setHarmonizer] = useState(null)
  const [validation, setValidation] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let mounted = true
    async function init() {
      setLoading(true)
      setError('')
      try {
        const [ov, harm, val] = await Promise.all([
          api.corridorOverview(),
          api.getHarmonizer(),
          api.getValidation(),
        ])
        if (!mounted) return
        setOverview(ov)
        setHarmonizer(harm)
        setValidation(val)
      } catch (err) {
        if (mounted) setError(err.message || 'Could not reach EcoGuard AI backend.')
      } finally {
        if (mounted) setLoading(false)
      }
    }
    init()
    return () => {
      mounted = false
    }
  }, [])

  const runSimulation = async (alnId, clim, mits) => {
    try {
      const payload = {
        alignment_id: alnId,
        climate_scenario: clim,
        mitigations: mits,
      }
      const [sim, did] = await Promise.all([
        api.simulateCorridor(payload),
        api.causalDid(payload),
      ])
      setSimResult(sim)
      setDidData(did)
    } catch (err) {
      setError(err.message || 'Simulation error.')
    }
  }

  useEffect(() => {
    runSimulation(alignmentId, climateScenario, mitigations)
  }, [alignmentId, climateScenario, mitigations])

  const handleToggleMitigation = (key) => {
    setMitigations((prev) => ({ ...prev, [key]: !prev[key] }))
  }

  const handleHarmonizerUpdated = (updated) => {
    setHarmonizer(updated)
    runSimulation(alignmentId, climateScenario, mitigations)
  }

  const renderPage = () => {
    if (loading && !overview) {
      return (
        <div className="p-12 text-center text-sm font-medium text-eco-800">
          Loading EcoGuard AI (AI 07) corridor models and validation benchmark...
        </div>
      )
    }
    if (error && !overview) {
      return (
        <div className="p-6 rounded-xl bg-red-50 border border-red-200 text-sm text-red-800">
          <strong>Backend Connection Error:</strong> {error}
        </div>
      )
    }

    switch (activeSection) {
      case 'corridor-map':
        return (
          <CorridorMapPage
            overview={overview}
            simResult={simResult}
            alignmentId={alignmentId}
            onSelectAlignment={setAlignmentId}
            mitigations={mitigations}
            onToggleMitigation={handleToggleMitigation}
            climateScenario={climateScenario}
          />
        )
      case 'causal-did':
        return <CausalDidPage didData={didData} />
      case 'harmonizer':
        return (
          <HarmonizerPage
            harmonizer={harmonizer}
            onHarmonizerUpdated={handleHarmonizerUpdated}
          />
        )
      case 'climate-pdf':
        return (
          <ClimatePdfPage
            overview={overview}
            simResult={simResult}
            alignmentId={alignmentId}
            climateScenario={climateScenario}
            onSelectScenario={setClimateScenario}
            mitigations={mitigations}
            onToggleMitigation={handleToggleMitigation}
          />
        )
      case 'validation':
        return <ValidationPage validation={validation} />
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
        {/* Global Mandatory Labels & Alignment Switcher */}
        <header className="sticky top-0 z-20 bg-white border-b border-emerald-100 px-4 lg:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden px-2.5 py-1.5 rounded-lg border border-emerald-200 text-eco-900 text-sm font-semibold"
            >
              ☰ Menu
            </button>
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-slate-500">Alignment:</span>
              <select
                value={alignmentId}
                onChange={(e) => setAlignmentId(e.target.value)}
                className="rounded-lg border border-emerald-200 bg-emerald-50/60 px-3 py-1.5 text-xs font-bold text-eco-950"
              >
                <option value="A">Alignment A — Direct Valley (Low Cost / High Impact)</option>
                <option value="B">Alignment B — Moderate Bypass</option>
                <option value="C">Alignment C — Eco-Aligned Ridge (Higher Cost / Low Impact)</option>
              </select>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="px-2.5 py-1 rounded-full bg-amber-50 text-amber-900 border border-amber-300 font-bold">
              Synthetic / Illustrative Demonstration Data
            </span>
            <span className="hidden md:inline-block px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 border border-slate-200 font-medium">
              Preliminary decision support · Not a legal EIA approval
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-7xl w-full mx-auto">
          {renderPage()}
        </main>
      </div>
    </div>
  )
}
