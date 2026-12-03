import React, { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend } from 'recharts'
import EcoMap from './EcoMap'
import { api } from '../api/client'

export default function RouteOptimizationView({ projectDetail, onRoutesUpdated }) {
  const [comparison, setComparison] = useState(projectDetail?.routes || null)
  const [editingIdx, setEditingIdx] = useState(null)
  const [customRoutes, setCustomRoutes] = useState([])
  const [running, setRunning] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    setComparison(projectDetail?.routes || null)
    if (projectDetail?.routes?.routes) {
      setCustomRoutes(
        projectDetail.routes.routes.map((r) => ({
          route_name: r.route_name,
          route_coordinates: r.route_coordinates,
        }))
      )
    }
    setEditingIdx(null)
  }, [projectDetail?.project?.id])

  if (!projectDetail) return null
  const { project, analysis } = projectDetail
  const routes = comparison?.routes || []

  const handleMapClick = (pt) => {
    if (editingIdx === null) return
    setCustomRoutes((prev) =>
      prev.map((r, i) =>
        i === editingIdx ? { ...r, route_coordinates: [...r.route_coordinates, pt] } : r
      )
    )
  }

  const handleRunComparison = async () => {
    setError('')
    const valid = customRoutes.filter((r) => r.route_coordinates.length >= 2)
    if (valid.length < 2) {
      setError('At least 2 alternative routes with 2+ waypoints each are required.')
      return
    }
    setRunning(true)
    try {
      const res = await api.compareRoutes(project.id, {
        routes: valid,
        buffer_meters: 500,
      })
      setComparison(res)
      setEditingIdx(null)
      onRoutesUpdated?.(res)
    } catch (err) {
      setError(err.message || 'Route comparison failed.')
    } finally {
      setRunning(false)
    }
  }

  const chartData = routes.map((r) => ({
    name: r.route_name.split('(')[0].trim(),
    'Env. Burden': r.environmental_risk_score,
    'Forest %': r.indicators?.forest_overlap_pct || 0,
    'Floodplain %': r.indicators?.flood_overlap_pct || 0,
    'Water %': r.indicators?.water_overlap_pct || 0,
  }))

  const mapRoutes = (editingIdx !== null ? customRoutes : routes).map((r) => ({
    ...r,
    isRecommended: r.route_name === comparison?.recommended_route_name,
  }))

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-eco-950">AI Alternative Route Comparison & Optimization</h1>
          <p className="text-sm text-slate-600">
            GeoPandas & Shapely spatial comparison across 2–3 alignments. Evaluates ecological & hazard exposure—never blindly selecting the shortest path.
          </p>
        </div>
        <button
          onClick={handleRunComparison}
          disabled={running}
          className="px-4 py-2 bg-eco-700 hover:bg-eco-800 text-white rounded-lg text-sm font-semibold shadow-sm"
        >
          {running ? 'Analyzing Alignments...' : 'Re-Run GeoPandas Route Comparison'}
        </button>
      </div>

      {comparison?.recommendation_explanation && (
        <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 space-y-1">
          <div className="text-sm font-bold text-eco-950">
            Recommended Alternative: {comparison.recommended_route_name}
          </div>
          <p className="text-xs text-eco-900 leading-relaxed">{comparison.recommendation_explanation}</p>
          <p className="text-[11px] text-slate-600">{comparison.disclaimer}</p>
        </div>
      )}

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700">{error}</div>
      )}

      {/* Map + Interactive Route Editor */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-eco-900">Alternative Alignments & Sensitive Layers</h2>
            <div className="flex flex-wrap gap-1.5">
              {customRoutes.map((r, idx) => (
                <button
                  key={idx}
                  onClick={() => setEditingIdx(editingIdx === idx ? null : idx)}
                  className={`px-2.5 py-1 rounded text-[11px] font-semibold border ${
                    editingIdx === idx
                      ? 'bg-eco-700 text-white border-eco-700'
                      : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-emerald-50'
                  }`}
                >
                  {editingIdx === idx ? `Drawing ${r.route_name.slice(0, 12)} (Click Map)` : `Redraw Route ${idx + 1}`}
                </button>
              ))}
              {editingIdx !== null && (
                <button
                  onClick={() =>
                    setCustomRoutes((prev) =>
                      prev.map((r, i) => (i === editingIdx ? { ...r, route_coordinates: [] } : r))
                    )
                  }
                  className="px-2.5 py-1 rounded text-[11px] font-semibold bg-red-50 text-red-700 border border-red-200"
                >
                  Clear Active Route
                </button>
              )}
            </div>
          </div>

          <EcoMap
            height="380px"
            alternativeRoutes={mapRoutes}
            geojsonLayers={analysis?.geojson_layers}
            activeLayerKeys={['forest', 'water', 'flood_zone', 'biodiversity', 'settlements']}
            interactiveDraw={editingIdx !== null}
            onAddPoint={handleMapClick}
          />
        </div>

        <div className="lg:col-span-5 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm">
          <h2 className="text-sm font-bold text-eco-900 mb-3">Environmental Exposure Comparison</h2>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="Env. Burden" fill="#14532d" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Forest %" fill="#22c55e" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Floodplain %" fill="#eab308" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Water %" fill="#0284c7" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Detailed Comparison Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {routes.map((r) => {
          const isRec = r.route_name === comparison?.recommended_route_name
          return (
            <div
              key={r.route_name}
              className={`bg-white rounded-xl p-5 border shadow-sm space-y-3 ${
                isRec ? 'border-eco-600 ring-2 ring-eco-200' : 'border-emerald-100'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="font-bold text-sm text-eco-950">{r.route_name}</h3>
                  <div className="text-xs text-slate-500">Length: <strong>{r.length_km} km</strong></div>
                </div>
                {isRec && (
                  <span className="px-2 py-0.5 rounded-full bg-eco-700 text-white text-[10px] font-bold">
                    RECOMMENDED
                  </span>
                )}
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs bg-slate-50 p-2.5 rounded-lg">
                <div>Env. Burden: <strong>{r.environmental_risk_score}/100</strong></div>
                <div>Risk Level: <strong>{r.risk_level}</strong></div>
                <div>Forest: <strong>{r.indicators?.forest_overlap_pct}%</strong></div>
                <div>Floodplain: <strong>{r.indicators?.flood_overlap_pct}%</strong></div>
                <div>Water Dist: <strong>{r.indicators?.min_distance_to_water_m} m</strong></div>
                <div>Settlement Pop: <strong>{r.indicators?.affected_population_estimate}</strong></div>
              </div>

              <div className="text-xs">
                <div className="font-semibold text-eco-800 mb-1">Environmental Advantages:</div>
                <ul className="list-disc list-inside text-slate-600 space-y-0.5">
                  {r.advantages.map((a, i) => (
                    <li key={i}>{a}</li>
                  ))}
                </ul>
              </div>

              <div className="text-xs">
                <div className="font-semibold text-red-700 mb-1">Disadvantages & Sensitivities:</div>
                <ul className="list-disc list-inside text-slate-600 space-y-0.5">
                  {r.disadvantages.map((d, i) => (
                    <li key={i}>{d}</li>
                  ))}
                </ul>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
