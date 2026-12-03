import React, { useState } from 'react'
import EcoMap from './EcoMap'
import { api } from '../api/client'

export function RecommendationsView({ projectDetail }) {
  if (!projectDetail) return null
  const { project, analysis } = projectDetail
  const mitigations = analysis?.mitigations || []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-eco-950">AI Mitigation & Recommendation Engine</h1>
        <p className="text-sm text-slate-600">
          Modular risk-linked mitigation measures and inspection flags generated for <strong>{project.name}</strong>.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {mitigations.map((m) => (
          <div key={m.id} className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-2.5">
            <div className="flex items-start justify-between gap-2">
              <h3 className="font-bold text-sm text-eco-950">{m.title}</h3>
              <span
                className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold ${
                  m.priority === 'Immediate'
                    ? 'bg-red-100 text-red-800'
                    : 'bg-emerald-100 text-eco-900'
                }`}
              >
                {m.priority} Priority
              </span>
            </div>
            <div className="text-xs text-slate-500">
              Linked Risk: <strong className="text-eco-800">{m.linked_risk}</strong> ({m.risk_level})
            </div>
            <p className="text-xs text-slate-700 leading-relaxed">{m.action}</p>
            {m.inspection_required && (
              <div className="pt-1 text-[11px] font-semibold text-amber-800">
                ⚠ Flagged for mandatory on-site environmental inspection
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

export function DigitalTwinView({ projectDetail }) {
  const [twinLayers, setTwinLayers] = useState([
    'forest',
    'water',
    'flood_zone',
    'settlements',
    'biodiversity',
    'changes',
  ])
  const [selectedRouteIdx, setSelectedRouteIdx] = useState(0)

  if (!projectDetail) return null
  const { project, analysis, routes, iot, cumulative } = projectDetail
  const altRoutes = routes?.routes || []
  const activeRoute = altRoutes[selectedRouteIdx] || {
    route_name: project.name,
    route_coordinates: project.route_coordinates,
    environmental_risk_score: analysis?.risk_prediction?.overall_risk_score,
    indicators: analysis?.geo_metrics,
  }

  const toggleLayer = (k) =>
    setTwinLayers((prev) => (prev.includes(k) ? prev.filter((x) => x !== k) : [...prev, k]))

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-eco-950">Environmental Digital Twin & Monitoring Hub</h1>
          <p className="text-sm text-slate-600">
            Unified spatial representation combining proposed alignments, sensitive layers, IoT telemetry prototypes, and cumulative regional impacts.
          </p>
        </div>
        {altRoutes.length > 0 && (
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold text-slate-600">Explore Alignment:</span>
            <select
              value={selectedRouteIdx}
              onChange={(e) => setSelectedRouteIdx(Number(e.target.value))}
              className="rounded-lg border border-emerald-200 bg-white px-3 py-1.5 text-xs font-semibold text-eco-900"
            >
              {altRoutes.map((r, i) => (
                <option key={i} value={i}>
                  {r.route_name} ({r.length_km} km)
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="text-xs text-slate-600">
            Active Digital Twin Route: <strong className="text-eco-950">{activeRoute.route_name}</strong> · Burden Score:{' '}
            <strong>{activeRoute.environmental_risk_score}/100</strong>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {['forest', 'water', 'flood_zone', 'settlements', 'biodiversity', 'changes'].map((k) => (
              <button
                key={k}
                onClick={() => toggleLayer(k)}
                className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border ${
                  twinLayers.includes(k)
                    ? 'bg-eco-700 text-white border-eco-700'
                    : 'bg-slate-50 text-slate-600 border-slate-200'
                }`}
              >
                {k.replace('_', ' ')}
              </button>
            ))}
          </div>
        </div>
        <EcoMap
          height="390px"
          routeCoordinates={activeRoute.route_coordinates}
          corridorCoordinates={activeRoute.indicators?.corridor_polygon_coords}
          geojsonLayers={analysis?.geojson_layers}
          activeLayerKeys={twinLayers}
        />
      </div>

      {/* IoT Environmental Monitoring + Cumulative Regional Impact */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-eco-900">IoT Environmental Sensor Telemetry</h2>
            <span className="px-2 py-0.5 rounded bg-amber-50 border border-amber-200 text-[11px] font-semibold text-amber-900">
              Sample Prototype Readings
            </span>
          </div>
          <p className="text-xs text-slate-500">{iot?.notice}</p>
          <div className="grid grid-cols-2 gap-3">
            {(iot?.stations || []).map((st) => (
              <div key={st.station_id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-eco-950">{st.category}</span>
                  <span className="px-1.5 py-0.5 rounded bg-emerald-100 text-eco-900 font-semibold text-[10px]">
                    {st.status}
                  </span>
                </div>
                <div className="text-lg font-bold text-eco-800">
                  {st.value} <span className="text-xs font-normal text-slate-500">{st.unit}</span>
                </div>
                <div className="text-[11px] text-slate-500">
                  {st.metric} (Limit: {st.threshold} {st.unit})
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-eco-900">Cumulative Environmental Impact Analysis</h2>
            <span className="px-2 py-0.5 rounded bg-amber-50 border border-amber-200 text-[11px] font-semibold text-amber-900">
              Preliminary Screening
            </span>
          </div>
          <p className="text-xs text-slate-500">{cumulative?.preliminary_notice}</p>
          <div className="space-y-2">
            {(cumulative?.cumulative_pressure_summary || []).map((item, idx) => (
              <div key={idx} className="p-2.5 rounded-lg bg-emerald-50/60 border border-emerald-100 text-xs">
                <div className="flex items-center justify-between font-bold text-eco-950">
                  <span>{item.resource}</span>
                  <span className="text-eco-800">{item.collective_pressure} Pressure</span>
                </div>
                <div className="text-slate-600 mt-0.5">{item.detail}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

export function AssistantView({ projectDetail }) {
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'Hello! Ask me about the major environmental risks, SHAP drivers, alternative route trade-offs, mitigation recommendations, or inspection priorities for the active project.',
    },
  ])
  const [loading, setLoading] = useState(false)

  if (!projectDetail) return null
  const { project } = projectDetail

  const quickPrompts = [
    'What are the major environmental risks in this project?',
    'Why is this route considered high risk?',
    'Which alternative route has lower environmental exposure?',
    'What mitigation measures are recommended?',
    'Which areas need further inspection?',
  ]

  const sendQuestion = async (qText) => {
    const text = qText.trim()
    if (!text) return
    setMessages((prev) => [...prev, { role: 'user', text }])
    setQuestion('')
    setLoading(true)
    try {
      const res = await api.askAssistant(project.id, text)
      setMessages((prev) => [...prev, { role: 'assistant', text: res.answer }])
    } catch (err) {
      setMessages((prev) => [...prev, { role: 'assistant', text: `Error: ${err.message}` }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-eco-950">AI Environmental Assistant</h1>
        <p className="text-sm text-slate-600">
          Grounded strictly in verified EcoGuard AI spatial, ML, and SHAP analysis results for <strong>{project.name}</strong>.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {quickPrompts.map((qp) => (
          <button
            key={qp}
            onClick={() => sendQuestion(qp)}
            className="px-3 py-1.5 rounded-full bg-emerald-50 hover:bg-emerald-100 text-eco-900 border border-emerald-200 text-xs font-medium"
          >
            {qp}
          </button>
        ))}
      </div>

      <div className="bg-white rounded-xl border border-emerald-100 shadow-sm flex flex-col h-[420px]">
        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {messages.map((m, idx) => (
            <div
              key={idx}
              className={`max-w-3xl rounded-xl px-4 py-3 text-xs whitespace-pre-line leading-relaxed ${
                m.role === 'user'
                  ? 'ml-auto bg-eco-700 text-white'
                  : 'mr-auto bg-emerald-50 border border-emerald-100 text-eco-950'
              }`}
            >
              {m.text}
            </div>
          ))}
          {loading && <div className="text-xs text-slate-400">Querying project analysis records...</div>}
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault()
            sendQuestion(question)
          }}
          className="p-3 border-t border-emerald-100 flex gap-2"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a question about this project's environmental assessment..."
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-eco-600 focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading}
            className="px-4 py-2 bg-eco-700 hover:bg-eco-800 text-white rounded-lg text-sm font-semibold"
          >
            Ask AI
          </button>
        </form>
      </div>
    </div>
  )
}

export function ReportsView({ projectDetail }) {
  if (!projectDetail) return null
  const { project, analysis } = projectDetail
  const qgis = analysis?.qgis_export || {}

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-eco-950">Explainable AI Environmental Assessment Reports</h1>
          <p className="text-sm text-slate-600">
            Generate and download the comprehensive 15-section PDF report and QGIS spatial project package for <strong>{project.name}</strong>.
          </p>
        </div>
        <a
          href={api.pdfUrl(project.id)}
          target="_blank"
          rel="noreferrer"
          className="px-4 py-2.5 bg-eco-700 hover:bg-eco-800 text-white rounded-lg text-sm font-semibold shadow-sm"
        >
          Download Comprehensive PDF Report
        </a>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <h2 className="text-sm font-bold text-eco-900">Included 15 PDF Report Sections</h2>
          <ol className="list-decimal list-inside text-xs text-slate-700 space-y-1 columns-1 sm:columns-2">
            <li>Project details</li>
            <li>Project location & route map</li>
            <li>Satellite sources & observation dates</li>
            <li>Environmental baseline analysis</li>
            <li>Land-cover classification</li>
            <li>Flood-risk assessment</li>
            <li>Vegetation-loss assessment</li>
            <li>Water-body impact assessment</li>
            <li>Soil erosion assessment</li>
            <li>Habitat & biodiversity assessment</li>
            <li>Settlement exposure</li>
            <li>Alternative route comparison</li>
            <li>Environmental risk summary (SHAP)</li>
            <li>AI-generated mitigation recommendations</li>
            <li>Data limitations & uncertainty</li>
          </ol>
        </div>

        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3 text-xs">
          <h2 className="text-sm font-bold text-eco-900">QGIS Desktop Spatial Export (.qgs + GeoJSON)</h2>
          <p className="text-slate-600">
            EcoGuard AI automatically exports GeoJSON overlays and a QGIS project file so GIS analysts can inspect all layers in QGIS Desktop.
          </p>
          <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 space-y-1 font-mono text-[11px]">
            <div><strong>QGIS Project File:</strong> {qgis.qgs_project_file || 'Generated on analysis'}</div>
            <div><strong>Exported Layers:</strong> {qgis.layer_count || 7} GeoJSON layers</div>
            <div><strong>Directory:</strong> {qgis.layers_dir || 'backend/app/data/qgis'}</div>
          </div>
        </div>
      </div>
    </div>
  )
}

export function SettingsView({ systemHealth, onRefresh }) {
  const [bufferM, setBufferM] = useState(500)
  const [saved, setSaved] = useState(false)

  const dbStatus = systemHealth?.database || {}
  const satStatus = systemHealth?.satellite || {}
  const models = systemHealth?.models || {}

  const handleSave = async (e) => {
    e.preventDefault()
    await api.updateSettings({ buffer_meters: Number(bufferM) })
    setSaved(true)
    onRefresh?.()
    setTimeout(() => setSaved(false), 2500)
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-eco-950">System Settings & Data Connections</h1>
        <p className="text-sm text-slate-600">
          Inspect live PostgreSQL + PostGIS status, Google Earth Engine connectivity, and active AI/ML engines.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-2 text-xs">
          <h2 className="text-sm font-bold text-eco-900">Database (PostgreSQL + PostGIS)</h2>
          <div>Mode: <strong>{dbStatus.db_mode}</strong></div>
          <div>PostGIS Extension: <strong>{dbStatus.postgis_available ? 'Connected' : 'Local JSON Fallback (Demo)'}</strong></div>
          <p className="text-slate-600">{dbStatus.note}</p>
        </div>

        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-2 text-xs">
          <h2 className="text-sm font-bold text-eco-900">Satellite Data (Google Earth Engine)</h2>
          <div>Status: <strong>{satStatus.gee_connected ? 'Live GEE Connected' : 'Demonstration Mode'}</strong></div>
          <p className="text-slate-600">{satStatus.message}</p>
          <ul className="list-disc list-inside text-slate-600">
            {(satStatus.supported_sensors || []).map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ul>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-2 text-xs">
          <h2 className="text-sm font-bold text-eco-900">Active AI/ML & Geospatial Stack</h2>
          <div><strong>Land-Cover Classifier:</strong> {models.baseline_classifier}</div>
          <div><strong>Multi-Hazard Risk Models:</strong> {models.risk_models}</div>
          <div><strong>Explainable AI:</strong> {models.explainability}</div>
          <div><strong>Geospatial Processing:</strong> {models.geospatial}</div>
        </div>

        <form onSubmit={handleSave} className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3 text-xs">
          <h2 className="text-sm font-bold text-eco-900">Analysis Defaults</h2>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Default Corridor Buffer (meters)</label>
            <input
              type="number"
              min={100}
              max={5000}
              value={bufferM}
              onChange={(e) => setBufferM(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 bg-eco-700 hover:bg-eco-800 text-white rounded-lg font-semibold"
          >
            Save Preferences
          </button>
          {saved && <span className="ml-3 text-eco-700 font-semibold">Saved!</span>}
        </form>
      </div>
    </div>
  )
}
