import React from 'react'
import EcoMap from './EcoMap'

export default function SatelliteMonitoringView({ projectDetail }) {
  if (!projectDetail) return null
  const { project, analysis, changes } = projectDetail
  if (!changes) return null

  const metrics = changes.metrics || {}
  const previews = changes.imagery_previews || {}
  const flags = changes.unauthorized_change_flags || []
  const s2 = changes.sensors?.sentinel_2 || {}
  const s1 = changes.sensors?.sentinel_1 || {}
  const ls = changes.sensors?.landsat || {}

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-eco-950">Dynamic Satellite Change Detection & Monitoring</h1>
          <p className="text-sm text-slate-600">
            Comparing historical scenes with the <strong>latest available satellite imagery</strong> (Sentinel-2 optical, Sentinel-1 SAR radar, Landsat archive) for <strong>{project.name}</strong>.
          </p>
        </div>
        <span className="px-3 py-1.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-eco-900 font-medium">
          {changes.terminology_note}
        </span>
      </div>

      {/* Sensor Metadata Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm text-xs space-y-1">
          <div className="font-bold text-eco-900 text-sm">Sentinel-2 MSI (Optical)</div>
          <div className="text-slate-600">Use: Vegetation & land-cover change (NDVI)</div>
          <div>Before: <strong>{s2.historical_observation_date}</strong> → Latest: <strong>{s2.latest_observation_date}</strong></div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm text-xs space-y-1">
          <div className="font-bold text-sky-900 text-sm">Sentinel-1 SAR GRD (Radar)</div>
          <div className="text-slate-600">Use: All-weather flood & water-edge detection</div>
          <div>Before: <strong>{s1.historical_observation_date}</strong> → Latest: <strong>{s1.latest_observation_date}</strong></div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm text-xs space-y-1">
          <div className="font-bold text-amber-900 text-sm">Landsat 8/9 Archive</div>
          <div className="text-slate-600">Use: Multi-year historical corridor baseline</div>
          <div>Before: <strong>{ls.historical_observation_date}</strong> → Latest: <strong>{ls.latest_observation_date}</strong></div>
        </div>
      </div>

      {/* Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs text-slate-500">Vegetation Reduction</div>
          <div className="text-2xl font-bold text-red-700 mt-1">{metrics.vegetation_reduction_pct}%</div>
          <div className="text-[11px] text-slate-500">NDVI: {metrics.mean_ndvi_before} → {metrics.mean_ndvi_after}</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs text-slate-500">SAR Flood Inundation Shift</div>
          <div className="text-2xl font-bold text-sky-700 mt-1">{metrics.flood_inundation_change_pct}%</div>
          <div className="text-[11px] text-slate-500">Sentinel-1 VV backscatter delta</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs text-slate-500">Land-Cover Transition</div>
          <div className="text-2xl font-bold text-amber-700 mt-1">{metrics.land_cover_change_pct}%</div>
          <div className="text-[11px] text-slate-500">Absolute spectral shift</div>
        </div>
        <div className="bg-white rounded-xl p-4 border border-emerald-100 shadow-sm">
          <div className="text-xs text-slate-500">Flagged Change Alerts</div>
          <div className="text-2xl font-bold text-eco-900 mt-1">{flags.length}</div>
          <div className="text-[11px] text-slate-500">Pending human verification</div>
        </div>
      </div>

      {/* Before / After Satellite Raster Previews */}
      <div className="bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-bold text-eco-900">Before-and-After Satellite Imagery & Change Mask</h2>
          <span className="text-xs text-amber-800 bg-amber-50 px-2.5 py-1 rounded border border-amber-200">
            {changes.is_demonstration_data ? 'Demonstration Rasterio GeoTIFF Imagery' : 'GEE Satellite Imagery'}
          </span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="border border-slate-200 rounded-lg p-3 text-center space-y-2">
            <div className="text-xs font-semibold text-slate-700">Historical Scene ({s2.historical_observation_date})</div>
            {previews.before_optical_png && (
              <img src={previews.before_optical_png} alt="Before satellite" className="w-full rounded border" />
            )}
          </div>
          <div className="border border-slate-200 rounded-lg p-3 text-center space-y-2">
            <div className="text-xs font-semibold text-slate-700">Latest Available Scene ({s2.latest_observation_date})</div>
            {previews.after_optical_png && (
              <img src={previews.after_optical_png} alt="After satellite" className="w-full rounded border" />
            )}
          </div>
          <div className="border border-slate-200 rounded-lg p-3 text-center space-y-2">
            <div className="text-xs font-semibold text-slate-700">Detected Change Mask (Red: Veg Loss · Blue: Flood)</div>
            {previews.change_highlight_png && (
              <img src={previews.change_highlight_png} alt="Change mask" className="w-full rounded border" />
            )}
          </div>
        </div>
      </div>

      {/* Map + Unauthorized Change Detection Flags */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <h2 className="text-sm font-bold text-eco-900">Affected Change Locations Map</h2>
          <EcoMap
            height="360px"
            routeCoordinates={project.route_coordinates}
            geojsonLayers={{
              ...analysis.geojson_layers,
              changes: changes.detected_changes_geojson,
            }}
            activeLayerKeys={['changes', 'water', 'forest']}
          />
        </div>

        <div className="lg:col-span-5 bg-white rounded-xl p-5 border border-emerald-100 shadow-sm space-y-3">
          <h2 className="text-sm font-bold text-eco-900">Unusual & Unauthorized Change Flags</h2>
          <p className="text-xs text-slate-500">
            Suspicious clearing or water-edge anomalies are flagged for human verification and are not automatically classified as illegal activity.
          </p>
          <div className="space-y-3">
            {flags.map((f) => (
              <div key={f.id} className="p-3.5 rounded-lg border border-amber-200 bg-amber-50/50 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-eco-950">{f.title}</span>
                  <span className="px-2 py-0.5 rounded bg-white border border-amber-300 font-semibold text-amber-900">
                    {f.severity}
                  </span>
                </div>
                <div className="text-slate-600">{f.sensor} · Affected: <strong>{f.affected_area_pct}%</strong></div>
                <div className="text-slate-600">Location: {f.location} | Window: {f.observation_window}</div>
                <div className="text-amber-900 font-semibold pt-1">{f.verification_status}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
