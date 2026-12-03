import React, { useState } from 'react'
import { api } from '../api/client'

export default function HarmonizerPage({ harmonizer, onHarmonizerUpdated }) {
  const [form, setForm] = useState({
    source_type: 'Groundwater Observation',
    title: '',
    organization: 'District Hydro Survey',
    observation_date: '2026-10-15',
    spatial_coverage_pct: 90,
    alignment_scope: 'All Alignments (A/B/C)',
    key_finding: '',
    linked_risks: ['Groundwater Recharge'],
  })
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  if (!harmonizer) return null
  const matrix = harmonizer.freshness_coverage_matrix || []
  const trace = harmonizer.evidence_trace || []

  const handleIngest = async (e) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const updated = await api.addHarmonizerRecord({
        ...form,
        spatial_coverage_pct: Number(form.spatial_coverage_pct),
      })
      onHarmonizerUpdated(updated)
      setForm({ ...form, title: '', key_finding: '' })
    } catch (err) {
      setError(err.message || 'Failed to ingest record.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-eco-950">Consultant Data Harmonizer & Evidence Trace</h1>
          <p className="text-sm text-slate-600">
            Ingests consultant reports, rainfall logs, and groundwater observations with mismatched dates & coverage, quantifying how gaps widen Monte Carlo uncertainty intervals.
          </p>
        </div>
        <div className="px-4 py-2 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-950 font-bold">
          Active Uncertainty Multiplier: {harmonizer.overall_uncertainty_multiplier}x
        </div>
      </div>

      <div className="p-4 rounded-xl bg-white border border-emerald-100 shadow-sm text-xs text-slate-700 leading-relaxed">
        <strong className="text-eco-950">Harmonizer Uncertainty Rule:</strong> {harmonizer.explanation}
      </div>

      {/* Data Freshness & Coverage Matrix */}
      <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
        <h2 className="text-sm font-bold text-eco-900">Data Freshness & Coverage Matrix</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead>
              <tr className="border-b border-emerald-100 text-slate-500 uppercase">
                <th className="py-2 pr-3">ID</th>
                <th className="py-2 pr-3">Stream</th>
                <th className="py-2 pr-3">Source Title & Organization</th>
                <th className="py-2 pr-3">Obs. Date</th>
                <th className="py-2 pr-3">Age</th>
                <th className="py-2 pr-3">Coverage</th>
                <th className="py-2 pr-3">Freshness Tier</th>
                <th className="py-2 pr-3">CI Multiplier</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {matrix.map((row) => (
                <tr key={row.id} className="hover:bg-emerald-50/40">
                  <td className="py-2.5 pr-3 font-mono font-bold text-eco-900">{row.id}</td>
                  <td className="py-2.5 pr-3 text-slate-700">{row.source_type}</td>
                  <td className="py-2.5 pr-3">
                    <div className="font-semibold text-slate-900">{row.title}</div>
                    <div className="text-[11px] text-slate-500">{row.organization}</div>
                  </td>
                  <td className="py-2.5 pr-3 font-mono">{row.observation_date}</td>
                  <td className="py-2.5 pr-3">{row.age_months} mo</td>
                  <td className="py-2.5 pr-3 font-semibold">{row.spatial_coverage_pct}%</td>
                  <td className="py-2.5 pr-3">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        row.freshness_tier.startsWith('High')
                          ? 'bg-emerald-100 text-emerald-800'
                          : row.freshness_tier.startsWith('Moderate')
                          ? 'bg-amber-100 text-amber-800'
                          : 'bg-red-100 text-red-800'
                      }`}
                    >
                      {row.freshness_tier}
                    </span>
                  </td>
                  <td className="py-2.5 pr-3 font-mono font-bold text-amber-800">
                    {row.uncertainty_widening_factor}x
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Evidence Traceability + Ingest New Record */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <h2 className="text-sm font-bold text-eco-900">Risk Flag Evidence Trace</h2>
          <p className="text-xs text-slate-500">
            Every predicted risk flag is directly traceable to its supporting field logs and coverage metrics.
          </p>
          <div className="space-y-3">
            {trace.map((item) => (
              <div key={item.metric_key} className="p-3.5 rounded-lg border border-emerald-100 bg-emerald-50/40 text-xs space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-eco-950">{item.risk_flag}</span>
                  <span className="text-[11px] text-slate-600">
                    Coverage: <strong>{item.combined_coverage_pct}%</strong> · Max Age: <strong>{item.oldest_record_months} mo</strong>
                  </span>
                </div>
                <div className="text-slate-600">{item.rationale}</div>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {item.supporting_records.map((sr) => (
                    <span
                      key={sr.id}
                      className="px-2 py-0.5 rounded bg-white border border-emerald-200 text-[11px] font-mono text-eco-900"
                    >
                      {sr.id} ({sr.observation_date}, {sr.spatial_coverage_pct}%)
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>

        <form
          onSubmit={handleIngest}
          className="lg:col-span-5 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3"
        >
          <h2 className="text-sm font-bold text-eco-900">Ingest New Field / Consultant Record</h2>
          <p className="text-xs text-slate-500">
            Adding fresher, higher-coverage observations immediately updates the matrix and narrows Monte Carlo uncertainty bands.
          </p>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Data Stream</label>
            <select
              value={form.source_type}
              onChange={(e) => setForm({ ...form, source_type: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
            >
              <option value="Consultant Report">Consultant Report</option>
              <option value="Rainfall Log">Rainfall Log</option>
              <option value="Groundwater Observation">Groundwater Observation</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Record Title *</label>
            <input
              required
              type="text"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="e.g., Q4 Piezometer & Infiltration Audit"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Observation Date</label>
              <input
                required
                type="date"
                value={form.observation_date}
                onChange={(e) => setForm({ ...form, observation_date: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Spatial Coverage (%)</label>
              <input
                required
                type="number"
                min={5}
                max={100}
                value={form.spatial_coverage_pct}
                onChange={(e) => setForm({ ...form, spatial_coverage_pct: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Linked Risk Category</label>
            <select
              value={form.linked_risks[0]}
              onChange={(e) => setForm({ ...form, linked_risks: [e.target.value] })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
            >
              <option value="Groundwater Recharge">Groundwater Recharge</option>
              <option value="Flooding/Drainage Risk">Flooding/Drainage Risk</option>
              <option value="Urban Temperature/Heat">Urban Temperature/Heat</option>
              <option value="Biodiversity Fragmentation">Biodiversity Fragmentation</option>
              <option value="Vegetation/Land-Use Loss">Vegetation/Land-Use Loss</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Key Field Finding *</label>
            <textarea
              required
              rows={2}
              value={form.key_finding}
              onChange={(e) => setForm({ ...form, key_finding: e.target.value })}
              placeholder="Summarize measurement or gap..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
          </div>
          {error && <div className="text-xs text-red-700">{error}</div>}
          <button
            type="submit"
            disabled={submitting}
            className="w-full py-2 bg-eco-700 hover:bg-eco-800 text-white rounded-lg text-xs font-semibold"
          >
            {submitting ? 'Harmonizing...' : 'Ingest & Recalculate Uncertainty'}
          </button>
        </form>
      </div>
    </div>
  )
}
