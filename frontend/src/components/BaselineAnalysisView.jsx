import React, { useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, CartesianGrid } from 'recharts'
import EcoMap from './EcoMap'

const LAYER_TOGGLES = [
  { key: 'landcover', label: 'AI Land Cover (8 Classes)' },
  { key: 'forest', label: 'Forest Reserves' },
  { key: 'water', label: 'Rivers, Lakes & Wetlands' },
  { key: 'flood_zone', label: 'Floodplain Zones' },
  { key: 'settlements', label: 'Residential Settlements' },
]

export default function BaselineAnalysisView({ projectDetail }) {
  const [activeLayers, setActiveLayers] = useState(['landcover', 'water', 'settlements'])

  if (!projectDetail) return null
  const { project, analysis } = projectDetail
  const baseline = analysis?.baseline || {}
  const spec = baseline.spectral_indices || {}
  const classes = baseline.classes || []
  const geo = analysis?.geo_metrics || {}

  const toggleLayer = (key) => {
    setActiveLayers((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-eco-950">AI Environmental Baseline Analysis</h1>
          <p className="text-sm text-slate-600">
            Pre-construction land-cover classification for <strong>{project.name}</strong> ({project.length_km} km).
          </p>
        </div>
        <div className="px-3 py-1.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-eco-900">
          <strong>Sources:</strong> {(baseline.satellite_sources || []).join(' · ')}
        </div>
      </div>

      {/* Data source & model notice */}
      <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm flex flex-wrap items-center justify-between gap-3 text-xs">
        <div>
          <span className="font-bold text-eco-900">Classifier:</span> {baseline.model_used}
        </div>
        <div>
          <span className="font-bold text-eco-900">Observation Date:</span> {baseline.observation_date}
        </div>
        <div>
          <span className="px-2 py-0.5 rounded bg-amber-50 border border-amber-200 text-amber-900 font-semibold">
            {baseline.data_source_label}
          </span>
        </div>
      </div>

      {/* Spectral Indices */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs text-slate-500">Analyzed Footprint</div>
          <div className="text-xl font-bold text-eco-900 mt-1">{baseline.total_analyzed_hectares} ha</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs text-slate-500">Mean NDVI (Vegetation)</div>
          <div className="text-xl font-bold text-eco-700 mt-1">{spec.mean_ndvi}</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs text-slate-500">Mean NDWI (Water)</div>
          <div className="text-xl font-bold text-sky-700 mt-1">{spec.mean_ndwi}</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs text-slate-500">Mean NDBI (Built-Up)</div>
          <div className="text-xl font-bold text-slate-700 mt-1">{spec.mean_ndbi}</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs text-slate-500">Elevation Range</div>
          <div className="text-xl font-bold text-eco-950 mt-1">
            {spec.min_elevation_m}–{spec.max_elevation_m} m
          </div>
        </div>
      </div>

      {/* Interactive Layer Map + Land Cover Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-eco-900">Classified Environmental Layers Map</h2>
            <div className="flex flex-wrap gap-1.5">
              {LAYER_TOGGLES.map((lt) => {
                const on = activeLayers.includes(lt.key)
                return (
                  <button
                    key={lt.key}
                    onClick={() => toggleLayer(lt.key)}
                    className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border transition-colors ${
                      on
                        ? 'bg-eco-700 text-white border-eco-700'
                        : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-emerald-50'
                    }`}
                  >
                    {lt.label}
                  </button>
                )
              })}
            </div>
          </div>

          <EcoMap
            height="410px"
            routeCoordinates={project.route_coordinates}
            corridorCoordinates={geo.corridor_polygon_coords}
            geojsonLayers={analysis.geojson_layers}
            activeLayerKeys={activeLayers}
          />
        </div>

        <div className="lg:col-span-5 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-eco-900">8-Class Land Cover Breakdown</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={classes} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" unit="%" tick={{ fontSize: 10 }} />
                <YAxis type="category" dataKey="name" width={135} tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="percentage" radius={[0, 4, 4, 0]}>
                  {classes.map((entry, idx) => (
                    <Cell key={idx} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="border-b border-emerald-100 text-slate-500">
                  <th className="py-1.5">Class</th>
                  <th className="py-1.5 text-right">Share</th>
                  <th className="py-1.5 text-right">Hectares</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {classes.map((c) => (
                  <tr key={c.class_id}>
                    <td className="py-1.5 flex items-center gap-2 font-medium text-slate-800">
                      <span className="w-2.5 h-2.5 rounded-sm shrink-0" style={{ background: c.color }} />
                      {c.name}
                    </td>
                    <td className="py-1.5 text-right">{c.percentage}%</td>
                    <td className="py-1.5 text-right text-slate-600">{c.area_hectares} ha</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}
