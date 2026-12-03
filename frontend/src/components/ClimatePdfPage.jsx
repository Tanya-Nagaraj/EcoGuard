import React from 'react'
import { api } from '../api/client'

export default function ClimatePdfPage({
  overview,
  simResult,
  alignmentId,
  climateScenario,
  onSelectScenario,
  mitigations,
  onToggleMitigation,
}) {
  const scenarios = overview?.climate_scenarios || []
  const projection = simResult?.projection
  const ruleMitigations = simResult?.rule_linked_mitigations || []
  const metrics = projection?.metrics || {}
  const trade = projection?.tradeoff || {}

  const pdfHref = api.pdfUrl({
    alignmentId,
    climateScenario,
    mitigations,
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-eco-950">Climate Scenarios, Mitigations & PDF Report</h1>
          <p className="text-sm text-slate-600">
            Stress-test the selected corridor under Normal, Heavy, and Extreme rainfall scenarios and export a transparent ReportLab PDF report.
          </p>
        </div>
        <a
          href={pdfHref}
          target="_blank"
          rel="noreferrer"
          className="px-4 py-2.5 bg-eco-700 hover:bg-eco-800 text-white rounded-lg text-sm font-semibold shadow-sm"
        >
          Export PDF Assessment Report
        </a>
      </div>

      {/* Explicit Scenario Simulation Notice */}
      <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-950">
        <strong>Scenario Simulation Notice:</strong> Normal, Heavy, and Extreme rainfall options represent parameterized hydrological stress tests on synthetic corridor baselines—<strong>not deterministic weather forecasts or climate predictions</strong>.
      </div>

      {/* Scenario Selector */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {scenarios.map((sc) => {
          const active = sc.id === climateScenario
          return (
            <button
              key={sc.id}
              onClick={() => onSelectScenario(sc.id)}
              className={`text-left rounded-xl p-4 border transition-all ${
                active
                  ? 'bg-eco-50 border-eco-700 ring-2 ring-eco-200 shadow-sm'
                  : 'bg-white border-emerald-100 hover:border-eco-400'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-bold text-sm text-eco-950">{sc.label}</span>
                <span className="text-xs font-mono font-bold text-sky-700">{sc.rainfall_multiplier}x</span>
              </div>
              <p className="text-xs text-slate-600 mt-1">{sc.description}</p>
            </button>
          )
        })}
      </div>

      {/* Year-10 Uncertainty Snapshot + Rule-Linked Mitigations */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <h2 className="text-sm font-bold text-eco-900">
            Rule-Linked Mitigations (Toggle Live)
          </h2>
          <div className="space-y-3">
            {ruleMitigations.map((m) => (
              <div
                key={m.key}
                className={`p-3.5 rounded-lg border text-xs space-y-1.5 ${
                  m.enabled ? 'bg-emerald-50 border-eco-500' : 'bg-slate-50 border-slate-200'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <label className="flex items-center gap-2 font-bold text-eco-950 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={m.enabled}
                      onChange={() => onToggleMitigation(m.key)}
                      className="w-4 h-4 accent-eco-700"
                    />
                    {m.title}
                  </label>
                  <span className="font-semibold text-eco-800">+${m.cost_musd}M</span>
                </div>
                <div className="text-slate-600">
                  <strong>Linked Risk:</strong> {m.linked_risk} · <strong>Current Year-10:</strong> {m.current_metric}
                </div>
                <div className="text-slate-600">{m.action}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-6 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <h2 className="text-sm font-bold text-eco-900">
            PDF Report Contents & Explicit Assumptions Preview
          </h2>
          <div className="text-xs text-slate-700 space-y-2">
            <div>
              <strong>Selected Alignment:</strong> {projection?.alignment?.name} (${trade.total_upfront_musd}M upfront vs. ${trade.projected_10yr_damage_musd}M 10-yr projected damage)
            </div>
            <div>
              <strong>Data Uncertainty Multiplier:</strong> {projection?.data_uncertainty_multiplier}x (from Consultant Data Harmonizer)
            </div>
            <div className="overflow-x-auto pt-1">
              <table className="w-full text-xs text-left border border-slate-200">
                <thead className="bg-eco-900 text-white">
                  <tr>
                    <th className="py-1.5 px-2">Year-10 Metric</th>
                    <th className="py-1.5 px-2">Mean</th>
                    <th className="py-1.5 px-2">90% CI [p05–p95]</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {Object.entries(metrics).map(([k, m]) => (
                    <tr key={k}>
                      <td className="py-1.5 px-2 font-medium">{m.label}</td>
                      <td className="py-1.5 px-2">{m.year_10_mean} {m.unit}</td>
                      <td className="py-1.5 px-2 font-mono">{m.year_10_p05} – {m.year_10_p95}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="text-[11px] text-slate-500 pt-1">
              The exported PDF explicitly documents Monte Carlo assumptions, DiD causal isolation vs. regional drought trends, data freshness limitations, and statutory EIA disclaimers.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
