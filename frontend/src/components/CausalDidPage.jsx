import React from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

export default function CausalDidPage({ didData }) {
  if (!didData) return null

  const gw = didData.groundwater_did || {}
  const fl = didData.flood_did || {}
  const panel = didData.panel_series || []
  const attrs = didData.feature_attributions || {}

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-eco-950">Causal Impact vs. Association (Difference-in-Differences)</h1>
          <p className="text-sm text-slate-600">
            Isolates true highway impact inside <strong>0–2 km corridor buffers</strong> from regional drought/climate trends observed in <strong>5–10 km matched control zones</strong>.
          </p>
        </div>
        <span className="px-3 py-1.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs font-semibold text-eco-900">
          {didData.alignment_name}
        </span>
      </div>

      {/* Causal vs Naive Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl p-4 border border-slate-200 shadow-sm">
          <div className="text-xs text-slate-500">Naive Before/After Drop</div>
          <div className="text-2xl font-bold text-slate-700 mt-1">{gw.naive_before_after_mm} mm/yr</div>
          <div className="text-[11px] text-slate-500 mt-1">Conflates road paving + drought</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-amber-200 shadow-sm">
          <div className="text-xs text-amber-800">Regional Drought Trend (Control)</div>
          <div className="text-2xl font-bold text-amber-700 mt-1">{gw.regional_drought_trend_mm} mm/yr</div>
          <div className="text-[11px] text-slate-500 mt-1">5–10 km matched control zone</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-eco-300 shadow-sm">
          <div className="text-xs text-eco-800 font-semibold">True Causal DiD Effect (ATT)</div>
          <div className="text-2xl font-bold text-eco-900 mt-1">{gw.causal_did_att_mm} mm/yr</div>
          <div className="text-[11px] text-slate-600 mt-1">
            95% CI: [{gw.ci95_low}, {gw.ci95_high}] mm/yr
          </div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-sky-200 shadow-sm">
          <div className="text-xs text-sky-800 font-semibold">Flood Risk Causal DiD (ATT)</div>
          <div className="text-2xl font-bold text-sky-800 mt-1">+{fl.causal_did_att_pts} pts</div>
          <div className="text-[11px] text-slate-600 mt-1">
            95% CI: [{fl.ci95_low}, {fl.ci95_high}] pts
          </div>
        </div>
      </div>

      <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-eco-950 leading-relaxed">
        <strong>Why Causal Isolation Matters:</strong> {gw.conjecture_avoided}
      </div>

      {/* DiD Parallel Trends Charts + Feature Attribution */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-2">
          <h2 className="text-sm font-bold text-eco-900">
            Groundwater Recharge: Corridor (0–2 km) vs. Matched Control (5–10 km)
          </h2>
          <p className="text-xs text-slate-500">
            Parallel pre-construction trajectory (2017–2020) followed by divergence post-2021 isolates true causal impact from the 2022–2024 regional drought.
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={panel}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="year" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} domain={['auto', 'auto']} unit=" mm" />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <ReferenceLine x="2021" stroke="#dc2626" strokeDasharray="4 4" label={{ value: 'Construction', fontSize: 10, fill: '#dc2626' }} />
                <Line type="monotone" dataKey="corridor_gw_mm" name="0–2 km Corridor (Treated)" stroke="#dc2626" strokeWidth={2.5} />
                <Line type="monotone" dataKey="control_gw_mm" name="5–10 km Control (Drought Baseline)" stroke="#0284c7" strokeWidth={2.5} strokeDasharray="5 4" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-2">
          <h2 className="text-sm font-bold text-eco-900">
            Feature Attribution / SHAP-Style Impact Drivers
          </h2>
          <p className="text-xs text-slate-500">
            Scikit-learn RandomForest directional attributions from baseline ({attrs.baseline_score}) to alignment score ({attrs.predicted_score}).
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={attrs.items || []} layout="vertical" margin={{ left: 25 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 10 }} />
                <YAxis type="category" dataKey="label" width={165} tick={{ fontSize: 10 }} />
                <Tooltip />
                <ReferenceLine x={0} stroke="#475569" />
                <Bar dataKey="attribution" name="Impact Contribution (pts)" radius={[0, 4, 4, 0]}>
                  {(attrs.items || []).map((item, idx) => (
                    <Cell key={idx} fill={item.attribution >= 0 ? '#dc2626' : '#16a34a'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  )
}
