import React, { useState } from 'react'
import EcoMap from './EcoMap'
import { api } from '../api/client'

const PRESET_COORDS = [
  [19.076, 73.12],
  [19.092, 73.148],
  [19.108, 73.175],
  [19.124, 73.205],
]

export default function NewProjectView({ onProjectCreated }) {
  const [form, setForm] = useState({
    name: '',
    infrastructure_type: 'Highway',
    location_name: '',
    description: '',
    start_date: '2027-03-01',
    expected_completion_date: '2029-12-31',
    length_km: '',
    buffer_meters: 500,
  })
  const [waypoints, setWaypoints] = useState([])
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleAddPoint = (pt) => {
    setWaypoints((prev) => [...prev, pt])
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    if (waypoints.length < 2) {
      setError('Please click at least 2 waypoints on the Leaflet map to draw the proposed route.')
      return
    }
    setSubmitting(true)
    try {
      const payload = {
        ...form,
        length_km: form.length_km ? Number(form.length_km) : null,
        buffer_meters: Number(form.buffer_meters),
        route_coordinates: waypoints,
      }
      const res = await api.createProject(payload)
      onProjectCreated(res)
    } catch (err) {
      setError(err.message || 'Failed to create project.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-eco-950">Infrastructure Project Registration</h1>
        <p className="text-sm text-slate-600">
          Enter project metadata and draw the proposed highway or infrastructure corridor directly on the interactive Leaflet map.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <form
          onSubmit={handleSubmit}
          className="lg:col-span-5 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-4"
        >
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Project Name *</label>
            <input
              required
              type="text"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="e.g., Sahyadri Eco-Bypass Expressway"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-eco-600 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Infrastructure Type</label>
              <select
                value={form.infrastructure_type}
                onChange={(e) => setForm({ ...form, infrastructure_type: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-eco-600 focus:outline-none"
              >
                <option value="Highway">Highway</option>
                <option value="Bridge">Bridge</option>
                <option value="Dam">Dam</option>
                <option value="Railway">Railway</option>
                <option value="Airport">Airport</option>
                <option value="Other Infrastructure">Other Infrastructure</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Buffer Radius (m)</label>
              <input
                type="number"
                min={100}
                max={5000}
                value={form.buffer_meters}
                onChange={(e) => setForm({ ...form, buffer_meters: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-eco-600 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Project Location *</label>
            <input
              required
              type="text"
              value={form.location_name}
              onChange={(e) => setForm({ ...form, location_name: e.target.value })}
              placeholder="e.g., Karjat–Khopoli Basin, Maharashtra"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-eco-600 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Project Description</label>
            <textarea
              rows={3}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Describe alignment goals, lanes, drainage structures, and terrain..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-eco-600 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Start Date</label>
              <input
                type="date"
                value={form.start_date}
                onChange={(e) => setForm({ ...form, start_date: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs focus:border-eco-600 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Expected Completion</label>
              <input
                type="date"
                value={form.expected_completion_date}
                onChange={(e) => setForm({ ...form, expected_completion_date: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs focus:border-eco-600 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Length (km, opt.)</label>
              <input
                type="number"
                step="0.1"
                value={form.length_km}
                onChange={(e) => setForm({ ...form, length_km: e.target.value })}
                placeholder="Auto"
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs focus:border-eco-600 focus:outline-none"
              />
            </div>
          </div>

          {error && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-2.5 bg-eco-700 hover:bg-eco-800 disabled:opacity-60 text-white font-semibold rounded-lg text-sm shadow"
          >
            {submitting ? 'Running Satellite, GIS & ML Analysis...' : 'Create Project & Run AI Environmental Analysis'}
          </button>
        </form>

        <div className="lg:col-span-7 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold text-eco-900">Draw Proposed Route on Leaflet Map</h2>
              <p className="text-xs text-slate-500">
                Click anywhere on the map to add route waypoints ({waypoints.length} points selected).
              </p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setWaypoints(PRESET_COORDS)}
                className="px-2.5 py-1.5 bg-emerald-50 hover:bg-emerald-100 text-eco-800 rounded-md text-xs font-semibold border border-emerald-200"
              >
                Load Sample Route
              </button>
              <button
                type="button"
                onClick={() => setWaypoints((prev) => prev.slice(0, -1))}
                className="px-2.5 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-md text-xs font-medium"
              >
                Undo Point
              </button>
              <button
                type="button"
                onClick={() => setWaypoints([])}
                className="px-2.5 py-1.5 bg-red-50 hover:bg-red-100 text-red-700 rounded-md text-xs font-medium"
              >
                Clear
              </button>
            </div>
          </div>

          <EcoMap
            center={[19.1, 73.16]}
            zoom={12}
            height="380px"
            routeCoordinates={waypoints}
            interactiveDraw={true}
            onAddPoint={handleAddPoint}
          />

          <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
            <div className="text-xs font-semibold text-slate-600 mb-1">Selected Route Coordinates [Lat, Lng]:</div>
            {waypoints.length === 0 ? (
              <div className="text-xs text-slate-400">No waypoints placed yet. Click on the map above or click "Load Sample Route".</div>
            ) : (
              <div className="flex flex-wrap gap-1.5">
                {waypoints.map((pt, i) => (
                  <span
                    key={i}
                    className="px-2 py-0.5 rounded bg-white border border-emerald-200 text-[11px] font-mono text-eco-900"
                  >
                    P{i + 1}: {pt[0]}, {pt[1]}
                  </span>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
