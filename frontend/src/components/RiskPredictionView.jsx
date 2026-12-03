import React from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, CartesianGrid } from 'recharts'

function LevelBadge({ level }) {
  const cls =
    level === 'High'
      ? 'bg-red-100 text-red-800 border-red-200'
      : level === 'Medium'
      ? 'bg-amber-100 text-amber-800 border-amber-200'
      : 'bg-emerald-100 text-emerald-800 border-emerald-200'
  return <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold border ${cls}`}>{level}</span>
}

export default function RiskPredictionView({ projectDetail }) {
  if (!projectDetail) return null
  const { project, analysis } = projectDetail
  const risk = analysis?.risk_prediction || {}
  const categories = risk.categories || []
  const globalShap = risk.global_shap_importance || []

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-eco-950">Multi-Hazard Environmental Risk Prediction</h1>
          <p className="text-sm text-slate-600">
            Separate XGBoost & Random Forest risk assessments with SHAP feature attributions for <strong>{project.name}</strong>.
          </p>
        </div>
        <div className="flex items-center gap-2 bg-white px-4 py-2 rounded-xl border border-emerald-200 shadow-sm">
          <span className="text-xs font-semibold text-slate-500">Overall Risk:</span>
          <LevelBadge level={risk.overall_risk_level} />
          <span className="text-sm font-bold text-eco-950">{risk.overall_risk_score}/100</span>
        </div>
      </div>

      <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">
        <strong>Transparency Notice:</strong> {risk.data_distinction_notice}
      </div>

      {/* Global SHAP Importance Chart + Overall Score Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm">
          <h2 className="text-sm font-bold text-eco-900 mb-1">Global SHAP Explainability (Mean |SHAP| Impact)</h2>
          <p className="text-xs text-slate-500 mb-3">
            Quantifies how strongly each spatial & environmental indicator drives risk scores across all 6 hazard models.
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={globalShap.slice(0, 7)} layout="vertical" margin={{ left: 25 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 10 }} />
                <YAxis type="category" dataKey="label" width={165} tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="mean_abs_shap" fill="#15803d" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm">
          <h2 className="text-sm font-bold text-eco-900 mb-1">6-Category Hazard Risk Profile</h2>
          <p className="text-xs text-slate-500 mb-3">
            Low (&lt;36) · Medium (36–61.9) · High (≥62)
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={categories}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="category"
                  tick={{ fontSize: 10 }}
                  tickFormatter={(v) => v.replace(' Risk', '')}
                />
                <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="score" radius={[4, 4, 0, 0]}>
                  {categories.map((c, idx) => (
                    <Cell
                      key={idx}
                      fill={c.level === 'High' ? '#dc2626' : c.level === 'Medium' ? '#eab308' : '#16a34a'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Individual 6 Hazard Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {categories.map((cat) => (
          <div
            key={cat.key}
            className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3"
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <h3 className="font-bold text-base text-eco-950">{cat.category}</h3>
                <div className="text-[11px] text-slate-500">
                  {cat.model_used} · <span className="text-eco-700 font-medium">{cat.prediction_type}</span>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-bold text-slate-800">{cat.score}/100</span>
                <LevelBadge level={cat.level} />
              </div>
            </div>

            <div>
              <div className="text-xs font-semibold text-slate-700 mb-1">Why this risk rating was assigned:</div>
              <ul className="list-disc list-inside text-xs text-slate-600 space-y-1">
                {cat.reasons.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </div>

            <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
              <div className="text-[11px] font-semibold text-slate-600 mb-1.5">
                Top SHAP Feature Contributions (pts):
              </div>
              <div className="space-y-1">
                {cat.shap_contributions.slice(0, 3).map((s) => (
                  <div key={s.feature} className="flex items-center justify-between text-[11px]">
                    <span className="text-slate-700">
                      {s.label}: <strong>{s.feature_value}</strong>
                    </span>
                    <span
                      className={`font-mono font-semibold ${
                        s.shap_value >= 0 ? 'text-red-700' : 'text-emerald-700'
                      }`}
                    >
                      {s.shap_value >= 0 ? `+${s.shap_value}` : s.shap_value}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
