import React from 'react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  CartesianGrid,
} from 'recharts'
import EcoMap from './EcoMap'

function RiskBadge({ level }) {
  const cls =
    level === 'High'
      ? 'bg-red-100 text-red-800 border-red-200'
      : level === 'Medium'
      ? 'bg-amber-100 text-amber-800 border-amber-200'
      : 'bg-emerald-100 text-emerald-800 border-emerald-200'
  return (
    <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${cls}`}>
      {level}
    </span>
  )
}

export default function DashboardView({ dashboard, onSelectProject, onNavigate }) {
  if (!dashboard) return null

  const exp = dashboard.exposure_averages || {}
  const riskDist = dashboard.risk_distribution || []
  const history = dashboard.project_history || []
  const changes = dashboard.recent_environmental_changes || []

  const exposureBarData = history.map((h) => ({
    name: h.name.length > 20 ? h.name.slice(0, 18) + '…' : h.name,
    Forest: h.forest_overlap_pct,
    Floodplain: h.flood_overlap_pct,
    Water: h.water_overlap_pct,
  }))

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-eco-950">Environmental Project Dashboard</h1>
          <p className="text-sm text-slate-600">
            Portfolio-wide environmental exposure, risk distribution, and recent satellite-detected changes.
          </p>
        </div>
        <button
          onClick={() => onNavigate('new-project')}
          className="px-4 py-2 bg-eco-700 hover:bg-eco-800 text-white rounded-lg text-sm font-semibold shadow-sm"
        >
          + Register New Infrastructure Project
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs font-medium text-slate-500 uppercase">Projects Analyzed</div>
          <div className="text-3xl font-bold text-eco-900 mt-1">{dashboard.total_projects}</div>
          <div className="text-xs text-eco-700 mt-1">
            {riskDist.map((r) => `${r.count} ${r.level}`).join(' · ')}
          </div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs font-medium text-slate-500 uppercase">Avg Forest Exposure</div>
          <div className="text-3xl font-bold text-eco-800 mt-1">{exp.avg_forest_exposure_pct}%</div>
          <div className="text-xs text-slate-500 mt-1">Corridor canopy overlap</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs font-medium text-slate-500 uppercase">Avg Water Exposure</div>
          <div className="text-3xl font-bold text-sky-700 mt-1">{exp.avg_water_exposure_pct}%</div>
          <div className="text-xs text-slate-500 mt-1">Rivers, lakes & wetlands</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs font-medium text-slate-500 uppercase">Avg Flood-Risk Zone</div>
          <div className="text-3xl font-bold text-amber-700 mt-1">{exp.avg_flood_risk_area_pct}%</div>
          <div className="text-xs text-slate-500 mt-1">Low-lying basin intersection</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs font-medium text-slate-500 uppercase">Affected Settlements</div>
          <div className="text-3xl font-bold text-orange-700 mt-1">
            {(exp.total_potentially_affected_residents || 0).toLocaleString()}
          </div>
          <div className="text-xs text-slate-500 mt-1">Est. residents in buffers</div>
        </div>
      </div>

      {/* Charts + Overview Map */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm">
          <h2 className="text-sm font-bold text-eco-900 mb-3">Risk Level Distribution</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={riskDist}
                  dataKey="count"
                  nameKey="level"
                  cx="50%"
                  cy="50%"
                  innerRadius={45}
                  outerRadius={78}
                  paddingAngle={4}
                >
                  {riskDist.map((entry, index) => (
                    <Cell key={index} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="flex justify-center gap-4 text-xs mt-1">
            {riskDist.map((r) => (
              <span key={r.level} className="flex items-center gap-1.5">
                <span className="w-2.5 h-2.5 rounded-full" style={{ background: r.color }} />
                {r.level}: <strong>{r.count}</strong>
              </span>
            ))}
          </div>
        </div>

        <div className="lg:col-span-2 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm">
          <h2 className="text-sm font-bold text-eco-900 mb-3">
            Corridor Exposure Comparison (% of 500m Buffer)
          </h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={exposureBarData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} unit="%" />
                <Tooltip />
                <Bar dataKey="Forest" fill="#15803d" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Floodplain" fill="#eab308" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Water" fill="#0284c7" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Portfolio Map + Recent Changes */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-bold text-eco-900">Active Infrastructure Alignments Map</h2>
            <span className="text-xs text-slate-500">Click markers for project details</span>
          </div>
          <EcoMap
            height="320px"
            projectMarkers={dashboard.projects || []}
          />
        </div>

        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-bold text-eco-900">Recent Environmental Changes</h2>
            <button
              onClick={() => onNavigate('satellite')}
              className="text-xs text-eco-700 font-semibold hover:underline"
            >
              View Monitoring →
            </button>
          </div>
          <div className="space-y-3 max-h-[320px] overflow-y-auto pr-1">
            {changes.map((chg, idx) => (
              <div
                key={idx}
                className="p-3 rounded-lg bg-emerald-50/60 border border-emerald-100 text-xs space-y-1"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-eco-950">{chg.title}</span>
                  <RiskBadge level={chg.severity} />
                </div>
                <div className="text-slate-600">{chg.project_name}</div>
                <div className="text-slate-500">
                  {chg.sensor} · {chg.observation_window}
                </div>
                <div className="text-amber-800 font-medium">{chg.verification_status}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Project Analysis History */}
      <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm">
        <h2 className="text-sm font-bold text-eco-900 mb-3">Project Analysis History</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-emerald-100 text-xs uppercase text-slate-500">
                <th className="py-2.5 pr-4">Project</th>
                <th className="py-2.5 pr-4">Type</th>
                <th className="py-2.5 pr-4">Location</th>
                <th className="py-2.5 pr-4">Length</th>
                <th className="py-2.5 pr-4">Risk Rating</th>
                <th className="py-2.5 pr-4">Forest / Flood</th>
                <th className="py-2.5 pr-4">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {history.map((item) => (
                <tr key={item.id} className="hover:bg-emerald-50/40">
                  <td className="py-3 pr-4 font-semibold text-eco-950">{item.name}</td>
                  <td className="py-3 pr-4 text-slate-600">{item.infrastructure_type}</td>
                  <td className="py-3 pr-4 text-slate-600">{item.location_name}</td>
                  <td className="py-3 pr-4 text-slate-700">{item.length_km} km</td>
                  <td className="py-3 pr-4">
                    <RiskBadge level={item.overall_risk} />
                  </td>
                  <td className="py-3 pr-4 text-xs text-slate-600">
                    {item.forest_overlap_pct}% forest · {item.flood_overlap_pct}% flood
                  </td>
                  <td className="py-3 pr-4">
                    <button
                      onClick={() => {
                        onSelectProject(item.id)
                        onNavigate('baseline')
                      }}
                      className="text-xs font-semibold text-eco-700 hover:text-eco-900 underline"
                    >
                      Inspect Analysis
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
