import React, { useState } from 'react'
import {
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import EcoMap from './EcoMap'

const LAYER_OPTIONS = [
  { key: 'agriculture', label: 'Agriculture' },
  { key: 'drainage', label: 'Drainage Paths' },
  { key: 'vegetation', label: 'Vegetation' },
  { key: 'settlements', label: 'Settlements' },
  { key: 'groundwater', label: 'Groundwater Zones' },
]

const MITIGATION_TOGGLES = [
  { key: 'permeable_shoulders', label: 'Permeable Shoulders & Recharge Wells (+$5.5M)' },
  { key: 'drainage_viaducts', label: 'Drainage Viaducts & Fauna Culverts (+$11.0M)' },
  { key: 'green_buffers', label: 'Native Green Buffers (+$4.2M)' },
]

function MonteCarloMetricChart({ metric, strokeColor, fillColor }) {
  const chartData = (metric.series || []).map((pt) => ({
    year: pt.year,
    mean: pt.mean,
    band: [pt.p05, pt.p95],
    p05: pt.p05,
    p95: pt.p95,
  }))

  return (
    <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm space-y-2">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="text-xs font-bold text-eco-950">{metric.label}</h3>
          <div className="text-[11px] text-slate-500">
            Year-10 Mean: <strong className="text-slate-800">{metric.year_10_mean} {metric.unit}</strong>
          </div>
        </div>
        <span className="px-2 py-0.5 rounded bg-emerald-50 border border-emerald-200 text-[10px] font-semibold text-eco-900">
          90% CI: {metric.year_10_p05}–{metric.year_10_p95}
        </span>
      </div>
      <div className="h-44">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="year" tick={{ fontSize: 10 }} />
            <YAxis tick={{ fontSize: 10 }} width={38} domain={['auto', 'auto']} />
            <Tooltip
              formatter={(value, name) => {
                if (name === '90% Uncertainty Band') {
                  return [`${value[0]} – ${value[1]} ${metric.unit}`, name]
                }
                return [`${value} ${metric.unit}`, name]
              }}
            />
            <Area
              type="monotone"
              dataKey="band"
              name="90% Uncertainty Band"
              stroke="none"
              fill={fillColor}
              fillOpacity={0.28}
            />
            <Line
              type="monotone"
              dataKey="mean"
              name="Mean Projection"
              stroke={strokeColor}
              strokeWidth={2.4}
              dot={{ r: 2.5 }}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export default function CorridorMapPage({
  overview,
  simResult,
  alignmentId,
  onSelectAlignment,
  mitigations,
  onToggleMitigation,
  climateScenario,
}) {
  const [activeLayers, setActiveLayers] = useState([
    'groundwater',
    'drainage',
    'vegetation',
    'settlements',
  ])

  const toggleLayer = (key) =>
    setActiveLayers((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    )

  const alignments = overview?.alignments || []
  const layers = overview?.layers || {}
  const projection = simResult?.projection
  const tradeoffs = simResult?.alignment_tradeoffs || []
  const metrics = projection?.metrics || {}
  const trade = projection?.tradeoff || {}

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-eco-950">Corridor Map & 3-Alignment Comparison</h1>
          <p className="text-sm text-slate-600">
            Compare Alignments A, B, and C across Shapely spatial overlays, 10-year Monte Carlo projections (90% CI), and Cost vs. Damage trade-offs.
          </p>
        </div>
        <span className="px-3 py-1.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-eco-900 font-semibold">
          Active Scenario: {climateScenario.toUpperCase()} · Uncertainty Multiplier: {projection?.data_uncertainty_multiplier || 1.0}x
        </span>
      </div>

      {/* Alignment Selector Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {alignments.map((aln) => {
          const active = aln.alignment_id === alignmentId
          const tRow = tradeoffs.find((t) => t.alignment_id === aln.alignment_id)
          return (
            <button
              key={aln.alignment_id}
              onClick={() => onSelectAlignment(aln.alignment_id)}
              className={`text-left rounded-xl p-4 border transition-all ${
                active
                  ? 'bg-white border-eco-700 ring-2 ring-eco-200 shadow-sm'
                  : 'bg-white border-emerald-100 hover:border-eco-400'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-bold text-sm text-eco-950">{aln.name}</span>
                <span
                  className="w-3 h-3 rounded-full shrink-0"
                  style={{ background: aln.color }}
                />
              </div>
              <p className="text-xs text-slate-600 mt-1 leading-relaxed">{aln.summary}</p>
              <div className="grid grid-cols-3 gap-2 mt-3 pt-2.5 border-t border-slate-100 text-[11px]">
                <div>
                  <div className="text-slate-400">Length</div>
                  <div className="font-bold text-slate-800">{aln.length_km} km</div>
                </div>
                <div>
                  <div className="text-slate-400">Upfront</div>
                  <div className="font-bold text-slate-800">${tRow?.total_upfront_musd ?? aln.upfront_cost_musd}M</div>
                </div>
                <div>
                  <div className="text-slate-400">10-Yr Damage</div>
                  <div className="font-bold text-red-700">${tRow?.projected_10yr_damage_musd ?? '—'}M</div>
                </div>
              </div>
            </button>
          )
        })}
      </div>

      {/* Map + Live Mitigation Toggles & Tradeoff Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-eco-900">Spatial Corridor & Environmental Layers</h2>
            <div className="flex flex-wrap gap-1.5">
              {LAYER_OPTIONS.map((opt) => {
                const on = activeLayers.includes(opt.key)
                return (
                  <button
                    key={opt.key}
                    onClick={() => toggleLayer(opt.key)}
                    className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border transition-colors ${
                      on
                        ? 'bg-eco-700 text-white border-eco-700'
                        : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-emerald-50'
                    }`}
                  >
                    {opt.label}
                  </button>
                )
              })}
            </div>
          </div>

          <EcoMap
            height="380px"
            alignments={alignments}
            selectedAlignmentId={alignmentId}
            layers={layers}
            activeLayerKeys={activeLayers}
            onSelectAlignment={onSelectAlignment}
          />

          {projection?.alignment && (
            <div className="grid grid-cols-5 gap-2 text-center bg-emerald-50/60 p-2.5 rounded-lg border border-emerald-100 text-[11px]">
              <div><div className="text-slate-500">Aquifer</div><strong>{projection.alignment.groundwater_overlap_pct}%</strong></div>
              <div><div className="text-slate-500">Drainage</div><strong>{projection.alignment.drainage_overlap_pct}%</strong></div>
              <div><div className="text-slate-500">Vegetation</div><strong>{projection.alignment.vegetation_overlap_pct}%</strong></div>
              <div><div className="text-slate-500">Agriculture</div><strong>{projection.alignment.agriculture_overlap_pct}%</strong></div>
              <div><div className="text-slate-500">Settlements</div><strong>{projection.alignment.settlement_overlap_pct}%</strong></div>
            </div>
          )}
        </div>

        <div className="lg:col-span-5 space-y-4">
          {/* Live Mitigation Toggles */}
          <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
            <h2 className="text-sm font-bold text-eco-900">Live Mitigation Toggles</h2>
            <p className="text-xs text-slate-500">
              Toggle engineering interventions to recalculate 10-year Monte Carlo projections and Cost vs. Damage trade-offs in real time.
            </p>
            <div className="space-y-2.5">
              {MITIGATION_TOGGLES.map((mt) => (
                <label
                  key={mt.key}
                  className="flex items-center justify-between gap-3 p-3 rounded-lg border border-emerald-100 bg-emerald-50/40 cursor-pointer hover:bg-emerald-50"
                >
                  <span className="text-xs font-semibold text-eco-950">{mt.label}</span>
                  <input
                    type="checkbox"
                    checked={Boolean(mitigations[mt.key])}
                    onChange={() => onToggleMitigation(mt.key)}
                    className="w-4 h-4 accent-eco-700"
                  />
                </label>
              ))}
            </div>
          </div>

          {/* Cost vs Damage Tradeoff Chart */}
          <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-eco-900">Cost vs. 10-Year Damage Trade-Off ($M)</h2>
              <span className="text-xs font-bold text-eco-900">
                Net Lifecycle: ${trade.net_lifecycle_cost_musd}M
              </span>
            </div>
            <div className="h-48">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={tradeoffs}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="alignment_id" tickFormatter={(v) => `Align ${v}`} tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 10 }} unit="M" />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="total_upfront_musd" name="Upfront + Mitigation ($M)" fill="#15803d" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="projected_10yr_damage_musd" name="10-Yr Damage ($M)" fill="#dc2626" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>

      {/* 10-Year Coupled Projections with 90% Monte Carlo Bands for ALL 5 Metrics */}
      <div>
        <h2 className="text-lg font-bold text-eco-950 mb-3">
          10-Year Coupled Projections (90% Monte Carlo Uncertainty Bands)
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {metrics.groundwater_recharge_mm && (
            <MonteCarloMetricChart
              metric={metrics.groundwater_recharge_mm}
              strokeColor="#0284c7"
              fillColor="#38bdf8"
            />
          )}
          {metrics.urban_temp_delta_c && (
            <MonteCarloMetricChart
              metric={metrics.urban_temp_delta_c}
              strokeColor="#ea580c"
              fillColor="#fb923c"
            />
          )}
          {metrics.flood_drainage_risk && (
            <MonteCarloMetricChart
              metric={metrics.flood_drainage_risk}
              strokeColor="#1d4ed8"
              fillColor="#60a5fa"
            />
          )}
          {metrics.biodiversity_fragmentation && (
            <MonteCarloMetricChart
              metric={metrics.biodiversity_fragmentation}
              strokeColor="#7c3aed"
              fillColor="#a78bfa"
            />
          )}
          {metrics.vegetation_landuse_loss_ha && (
            <MonteCarloMetricChart
              metric={metrics.vegetation_landuse_loss_ha}
              strokeColor="#15803d"
              fillColor="#4ade80"
            />
          )}
        </div>
      </div>
    </div>
  )
}
