import React from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

export default function ValidationPage({ validation }) {
  if (!validation) return null
  const metrics = validation.metrics || {}
  const cases = validation.cases || []
  const limitations = validation.limitations || []

  const chartCases = cases.slice(0, 15).map((c) => ({
    case_id: c.case_id,
    True: c.true_causal_gw_mm,
    DiD_Predicted: c.did_predicted_mm,
    Naive: c.naive_before_after_mm,
  }))

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-eco-950">Validation & Limitations (30 Synthetic Historical Corridors)</h1>
        <p className="text-sm text-slate-600">
          Live output from <code className="px-1.5 py-0.5 rounded bg-slate-100 text-xs">backend/app/validation.py</code> benchmarking our DiD causal & Monte Carlo uncertainty engine across 20 constructed corridors and 10 drought-only placebo corridors.
        </p>
      </div>

      {/* 3 Key Benchmark KPIs */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm">
          <div className="text-xs font-semibold text-slate-500 uppercase">Prediction RMSE</div>
          <div className="text-3xl font-bold text-eco-900 mt-1">{metrics.prediction_rmse_mm} mm/yr</div>
          <div className="text-xs text-slate-500 mt-1">Across {validation.total_cases} synthetic ground-truth cases</div>
        </div>
        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm">
          <div className="text-xs font-semibold text-slate-500 uppercase">90% Uncertainty Calibration Coverage</div>
          <div className="text-3xl font-bold text-sky-700 mt-1">{metrics.uncertainty_90_calibration_coverage_pct}%</div>
          <div className="text-xs text-slate-500 mt-1">Target: ~90% true values inside [p05, p95]</div>
        </div>
        <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm">
          <div className="text-xs font-semibold text-slate-500 uppercase">False-Causality Rejection Rate</div>
          <div className="text-3xl font-bold text-eco-700 mt-1">{metrics.false_causality_rejection_rate_pct}%</div>
          <div className="text-xs text-slate-500 mt-1">Placebo drought-only corridors rejected ({validation.placebo_corridors} cases)</div>
        </div>
      </div>

      {/* Benchmark Chart */}
      <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-2">
        <h2 className="text-sm font-bold text-eco-900">
          Ground-Truth Causal Effect vs. DiD Prediction vs. Naive Before/After (First 15 Cases)
        </h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartCases}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="case_id" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} unit=" mm" />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Bar dataKey="True" name="True Causal Impact (mm/yr)" fill="#14532d" radius={[3, 3, 0, 0]} />
              <Bar dataKey="DiD_Predicted" name="DiD Predicted (mm/yr)" fill="#0284c7" radius={[3, 3, 0, 0]} />
              <Bar dataKey="Naive" name="Naive Before/After (Confounded)" fill="#f59e0b" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 30-Case Table + Explicit Limitations */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <h2 className="text-sm font-bold text-eco-900">30 Synthetic Historical Corridor Validation Cases</h2>
          <div className="overflow-x-auto max-h-80 overflow-y-auto">
            <table className="w-full text-xs text-left">
              <thead className="sticky top-0 bg-white border-b border-emerald-100 text-slate-500">
                <tr>
                  <th className="py-2 pr-2">Case</th>
                  <th className="py-2 pr-2">Scenario Type</th>
                  <th className="py-2 pr-2">True</th>
                  <th className="py-2 pr-2">DiD Pred</th>
                  <th className="py-2 pr-2">90% CI</th>
                  <th className="py-2 pr-2">In 90% CI?</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {cases.map((c) => (
                  <tr key={c.case_id}>
                    <td className="py-1.5 pr-2 font-mono font-semibold">{c.case_id}</td>
                    <td className="py-1.5 pr-2 text-slate-600">{c.case_type}</td>
                    <td className="py-1.5 pr-2 font-mono">{c.true_causal_gw_mm}</td>
                    <td className="py-1.5 pr-2 font-mono">{c.did_predicted_mm}</td>
                    <td className="py-1.5 pr-2 font-mono text-[11px]">[{c.ci90_low}, {c.ci90_high}]</td>
                    <td className="py-1.5 pr-2">
                      <span className={c.within_90_ci ? 'text-eco-700 font-bold' : 'text-red-700 font-bold'}>
                        {c.within_90_ci ? 'Yes' : 'No'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="lg:col-span-4 bg-white rounded-xl p-5 border border-amber-200 shadow-sm space-y-3">
          <h2 className="text-sm font-bold text-amber-950">Explicit Model & Data Limitations</h2>
          <ul className="list-disc list-inside text-xs text-slate-700 space-y-2 leading-relaxed">
            {limitations.map((lim, i) => (
              <li key={i}>{lim}</li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  )
}
