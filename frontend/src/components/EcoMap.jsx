import React, { useEffect, useRef } from 'react'
import L from 'leaflet'

const LAYER_STYLES = {
  agriculture: { color: '#ca8a04', fillColor: '#eab308', fillOpacity: 0.32, weight: 1.5 },
  drainage: { color: '#0369a1', fillColor: '#38bdf8', fillOpacity: 0.45, weight: 2 },
  vegetation: { color: '#15803d', fillColor: '#22c55e', fillOpacity: 0.34, weight: 1.5 },
  settlements: { color: '#c2410c', fillColor: '#fb923c', fillOpacity: 0.42, weight: 1.5 },
  groundwater: { color: '#0284c7', fillColor: '#7dd3fc', fillOpacity: 0.25, weight: 1.5, dashArray: '5,4' },
}

export default function EcoMap({
  height = '410px',
  alignments = [],
  selectedAlignmentId = 'A',
  layers = {},
  activeLayerKeys = [],
  onSelectAlignment = null,
}) {
  const containerRef = useRef(null)
  const mapRef = useRef(null)
  const groupRef = useRef(null)
  const fittedRef = useRef(false)

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return
    const map = L.map(containerRef.current, {
      center: [18.932, 73.354],
      zoom: 13,
      scrollWheelZoom: true,
    })
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 18,
    }).addTo(map)
    const group = L.layerGroup().addTo(map)
    mapRef.current = map
    groupRef.current = group

    return () => {
      map.remove()
      mapRef.current = null
      groupRef.current = null
      fittedRef.current = false
    }
  }, [])

  useEffect(() => {
    const map = mapRef.current
    const group = groupRef.current
    if (!map || !group) return

    group.clearLayers()
    const allPts = []

    // 1. Toggleable spatial layers
    activeLayerKeys.forEach((key) => {
      const fc = layers?.[key]
      if (!fc || !fc.features) return
      L.geoJSON(fc, {
        style: () => LAYER_STYLES[key] || { color: '#15803d', fillOpacity: 0.3, weight: 1.5 },
        onEachFeature: (feature, layer) => {
          const p = feature.properties || {}
          layer.bindPopup(`<div class="text-xs"><strong>${p.name}</strong><br/>${p.category}</div>`)
        },
      }).addTo(group)
    })

    // 2. Selected alignment 500m corridor buffer
    const selected = alignments.find((a) => a.alignment_id === selectedAlignmentId)
    if (selected?.corridor_polygon_coords?.length >= 3) {
      L.polygon(selected.corridor_polygon_coords, {
        color: selected.color,
        fillColor: selected.color,
        fillOpacity: 0.16,
        weight: 1.5,
        dashArray: '4,4',
      })
        .bindPopup(`<div class="text-xs"><strong>${selected.name}</strong><br/>500m Assessment Buffer</div>`)
        .addTo(group)
    }

    // 3. All 3 alignments
    alignments.forEach((aln) => {
      const isSel = aln.alignment_id === selectedAlignmentId
      aln.coordinates.forEach((pt) => allPts.push(pt))
      const line = L.polyline(aln.coordinates, {
        color: aln.color,
        weight: isSel ? 6 : 3.5,
        opacity: isSel ? 0.96 : 0.58,
        dashArray: isSel ? null : '7,5',
      }).addTo(group)

      line.bindPopup(
        `<div class="text-xs"><strong>${aln.name}</strong><br/>Length: ${aln.length_km} km<br/>Base Cost: $${aln.upfront_cost_musd}M</div>`
      )
      if (onSelectAlignment) {
        line.on('click', () => onSelectAlignment(aln.alignment_id))
      }
    })

    if (!fittedRef.current && allPts.length >= 2) {
      map.fitBounds(L.latLngBounds(allPts), { padding: [26, 26], maxZoom: 13 })
      fittedRef.current = true
    }
  }, [alignments, selectedAlignmentId, layers, activeLayerKeys, onSelectAlignment])

  return (
    <div
      ref={containerRef}
      style={{ height, width: '100%' }}
      className="rounded-xl border border-emerald-200 shadow-inner overflow-hidden"
    />
  )
}
