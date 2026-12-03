import React, { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts'
import EcoMap from './EcoMap'
import { api } from '../api/client'

export function ClimateSimulationView({ projectDetail }) {
  const [scenario, setScenario] = useState('heavy')
  const [simResult, setSimResult] = useState(null)
  const [loading, setLoading] = useState(false)

  const runSim = async (sc) => {
    if (!projectDetail?.project?.id) return
    setScenario(sc)
    setLoading(true)
    try {
      const res = await api.simulateClimate(projectDetail.project.id, sc)
      setSimResult(res)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    runSim('heavy')
  }, [projectDetail?.project?.id])

  if (!projectDetail) return null
  const { project, analysis } = projectDetail

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-eco-950">Climate & Extreme Weather Scenario Simulator</h1>
          <p className="text-sm text-slate-600">
            Examine how Normal, Heavy, and Extreme rainfall stress affects flood exposure along <strong>{project.name}</strong>.
          </p>
        </div>
        <div className="flex gap-2">
          {[
            { id: 'normal', label: 'Normal Rainfall' },
            { id: 'heavy', label: 'Heavy Rainfall' },
            { id: 'extreme', label: 'Extreme Rainfall' },
          ].map((btn) => (
            <button
              key={btn.id}
              onClick={() => runSim(btn.id)}
              className={`px-3.5 py-2 rounded-lg text-xs font-semibold border transition-colors ${
                scenario === btn.id
                  ? 'bg-eco-700 text-white border-eco-700 shadow-sm'
                  : 'bg-white text-slate-700 border-emerald-200 hover:bg-emerald-50'
              }`}
            >
              {btn.label}
            </button>
          ))}
        </div>
      </div>

      {simResult && (
        <>
          <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">
            <strong>Scenario Simulation Notice:</strong> {simResult.disclaimer}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
              <div className="text-xs text-slate-500">Simulated Rainfall</div>
              <div className="text-2xl font-bold text-sky-700 mt-1">{simResult.simulated_rainfall_mm} mm/yr</div>
              <div className="text-xs text-slate-500 mt-0.5">Runoff factor: {simResult.runoff_multiplier}x</div>
            </div>
            <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
              <div className="text-xs text-slate-500">Est. Flood Depth Rise</div>
              <div className="text-2xl font-bold text-blue-800 mt-1">+{simResult.estimated_flood_depth_rise_m} m</div>
              <div className="text-xs text-slate-500 mt-0.5">Lowland floodplain surge</div>
            </div>
            <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
              <div className="text-xs text-slate-500">Simulated Flood Risk</div>
              <div className="text-2xl font-bold text-red-700 mt-1">
                {simResult.flood_risk?.score}/100 ({simResult.flood_risk?.level})
              </div>
              <div className="text-xs text-slate-500 mt-0.5">{simResult.flood_risk?.model_used}</div>
            </div>
            <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
              <div className="text-xs text-slate-500">Soil Erosion Under Stress</div>
              <div className="text-2xl font-bold text-amber-700 mt-1">
                {simResult.soil_erosion_risk?.score}/100 ({simResult.soil_erosion_risk?.level})
              </div>
              <div className="text-xs text-slate-500 mt-0.5">Cut-slope saturation</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
              <h2 className="text-sm font-bold text-eco-900">
                Vulnerable Corridor Sections ({loading ? 'Updating...' : simResult.label})
              </h2>
              <EcoMap
                height="350px"
                routeCoordinates={project.route_coordinates}
                geojsonLayers={analysis?.geojson_layers}
                activeLayerKeys={['flood_zone', 'water']}
                vulnerableSections={simResult.vulnerable_sections}
              />
            </div>

            <div className="lg:col-span-5 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-4">
              <h2 className="text-sm font-bold text-eco-900">Section-Wise Flood Exposure</h2>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={simResult.vulnerable_sections}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="section" tick={{ fontSize: 9 }} tickFormatter={(v) => v.split('(')[0]} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 10 }} />
                    <Tooltip />
                    <Bar dataKey="flood_exposure_index" fill="#0284c7" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="space-y-2">
                {simResult.vulnerable_sections.map((sec, idx) => (
                  <div key={idx} className="flex items-center justify-between text-xs p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                    <div>
                      <div className="font-semibold text-slate-800">{sec.section}</div>
                      <div className="text-slate-500">Est. depth rise: +{sec.estimated_inundation_depth_m} m</div>
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded-full font-bold ${
                        sec.status === 'Critical'
                          ? 'bg-red-100 text-red-800'
                          : sec.status === 'Watch'
                          ? 'bg-amber-100 text-amber-800'
                          : 'bg-emerald-100 text-emerald-800'
                      }`}
                    >
                      {sec.status} ({sec.flood_exposure_index})
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  )
}

export function BiodiversityView({ projectDetail }) {
  if (!projectDetail) return null
  const { project, analysis } = projectDetail
  const bio = analysis?.biodiversity || {}
  const locations = bio.sensitive_locations || []

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-eco-950">Biodiversity & Wildlife Impact Assessment</h1>
          <p className="text-sm text-slate-600">
            Protected area proximity, forest corridors, and habitat fragmentation screening for <strong>{project.name}</strong>.
          </p>
        </div>
        <span className="px-3 py-1.5 rounded-full bg-emerald-100 text-eco-900 border border-emerald-300 text-xs font-bold">
          Fragmentation Risk: {bio.fragmentation_risk}
        </span>
      </div>

      <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-950">
        <strong>Expert Ecological Verification Required:</strong> {bio.expert_verification_notice}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs text-slate-500">Protected / Corridor Overlap</div>
          <div className="text-2xl font-bold text-eco-900 mt-1">{bio.biodiversity_overlap_pct}%</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs text-slate-500">Min Distance to Protected Area</div>
          <div className="text-2xl font-bold text-eco-800 mt-1">{bio.min_distance_to_protected_m} m</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs text-slate-500">Intersecting Sensitive Zones</div>
          <div className="text-sm font-bold text-eco-950 mt-2">
            {(bio.intersecting_zones || []).length > 0
              ? bio.intersecting_zones.join(', ')
              : 'None directly intersected (buffer proximity watch)'}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <h2 className="text-sm font-bold text-eco-900">Protected Areas & Wildlife Corridors Map</h2>
          <EcoMap
            height="360px"
            routeCoordinates={project.route_coordinates}
            corridorCoordinates={analysis?.geo_metrics?.corridor_polygon_coords}
            geojsonLayers={analysis?.geojson_layers}
            activeLayerKeys={['biodiversity', 'forest', 'water']}
          />
        </div>

        <div className="lg:col-span-5 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <h2 className="text-sm font-bold text-eco-900">Sensitive Ecological Findings</h2>
          <div className="space-y-3">
            {locations.map((loc, idx) => (
              <div key={idx} className="p-3.5 rounded-lg border border-emerald-200 bg-emerald-50/50 text-xs space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-eco-950">{loc.zone_name}</span>
                  <span
                    className={`px-2 py-0.5 rounded font-semibold ${
                      loc.intersects_corridor
                        ? 'bg-red-100 text-red-800'
                        : 'bg-emerald-100 text-emerald-800'
                    }`}
                  >
                    {loc.intersects_corridor ? 'Direct Overlap' : 'Buffer Proximity'}
                  </span>
                </div>
                <div className="text-slate-600 font-medium">{loc.designation}</div>
                <p className="text-slate-700 leading-relaxed">{loc.ecological_concern}</p>
                <div className="text-amber-800 font-semibold">
                  ✓ Flagged for field ecological verification
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
