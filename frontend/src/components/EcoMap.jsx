import React, { useEffect, useRef } from 'react'
import L from 'leaflet'

export default function EcoMap({
  center = [17.53, 73.53],
  zoom = 12,
  height = '400px',
  routeCoordinates = [],
  corridorCoordinates = [],
  alternativeRoutes = [],
  geojsonLayers = {},
  activeLayerKeys = [],
  projectMarkers = [],
  vulnerableSections = [],
  interactiveDraw = false,
  onAddPoint = null,
}) {
  const containerRef = useRef(null)
  const mapRef = useRef(null)
  const layerGroupRef = useRef(null)
  const onAddPointRef = useRef(onAddPoint)

  useEffect(() => {
    onAddPointRef.current = onAddPoint
  }, [onAddPoint])

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return

    const map = L.map(containerRef.current, {
      center,
      zoom,
      scrollWheelZoom: true,
    })

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 18,
    }).addTo(map)

    const group = L.layerGroup().addTo(map)
    mapRef.current = map
    layerGroupRef.current = group

    map.on('click', (e) => {
      if (onAddPointRef.current) {
        onAddPointRef.current([
          Number(e.latlng.lat.toFixed(5)),
          Number(e.latlng.lng.toFixed(5)),
        ])
      }
    })

    return () => {
      map.remove()
      mapRef.current = null
      layerGroupRef.current = null
    }
  }, [])

  useEffect(() => {
    const map = mapRef.current
    const group = layerGroupRef.current
    if (!map || !group) return

    group.clearLayers()
    const boundsPoints = []

    const layerStyles = {
      forest: { color: '#14532d', fillColor: '#166534', fillOpacity: 0.35, weight: 1.5 },
      water: { color: '#0284c7', fillColor: '#38bdf8', fillOpacity: 0.45, weight: 1.5 },
      flood_zone: { color: '#1d4ed8', fillColor: '#60a5fa', fillOpacity: 0.25, weight: 1.5, dashArray: '5,4' },
      settlements: { color: '#c2410c', fillColor: '#fb923c', fillOpacity: 0.42, weight: 1.5 },
      biodiversity: { color: '#15803d', fillColor: '#4ade80', fillOpacity: 0.3, weight: 2, dashArray: '6,3' },
      changes: { color: '#dc2626', fillColor: '#ef4444', fillOpacity: 0.45, weight: 2 },
    }

    // 1. GeoJSON environmental layers
    activeLayerKeys.forEach((key) => {
      const fc = geojsonLayers?.[key]
      if (!fc || !fc.features || fc.features.length === 0) return

      L.geoJSON(fc, {
        style: (feature) => {
          if (key === 'landcover') {
            return {
              color: feature?.properties?.color || '#16a34a',
              fillColor: feature?.properties?.color || '#16a34a',
              fillOpacity: 0.48,
              weight: 0.6,
            }
          }
          if (key === 'changes' && feature?.properties?.color) {
            return {
              color: feature.properties.color,
              fillColor: feature.properties.color,
              fillOpacity: 0.48,
              weight: 2,
            }
          }
          return layerStyles[key] || { color: '#15803d', fillOpacity: 0.3, weight: 1.5 }
        },
        onEachFeature: (feature, layer) => {
          const props = feature.properties || {}
          const label =
            props.land_cover ||
            props.change_type ||
            props.name ||
            props.zone_name ||
            key
          const details = Object.entries(props)
            .filter(([k]) => !['color', 'class_id'].includes(k))
            .slice(0, 4)
            .map(([k, v]) => `<div><strong>${k}:</strong> ${v}</div>`)
            .join('')
          layer.bindPopup(`<div class="text-xs"><strong>${label}</strong>${details}</div>`)
        },
      }).addTo(group)
    })

    // 2. Corridor buffer polygon
    if (corridorCoordinates && corridorCoordinates.length >= 3) {
      L.polygon(corridorCoordinates, {
        color: '#16a34a',
        fillColor: '#86efac',
        fillOpacity: 0.18,
        weight: 1.5,
        dashArray: '4,4',
      })
        .bindPopup('Proposed Highway Environmental Buffer Corridor')
        .addTo(group)
    }

    // 3. Alternative routes comparison
    const altPalette = ['#15803d', '#0284c7', '#d97706']
    if (alternativeRoutes && alternativeRoutes.length > 0) {
      alternativeRoutes.forEach((r, idx) => {
        if (!r.route_coordinates || r.route_coordinates.length < 2) return
        const color = r.isRecommended ? '#16a34a' : altPalette[idx % altPalette.length]
        L.polyline(r.route_coordinates, {
          color,
          weight: r.isRecommended ? 6 : 4,
          opacity: r.isRecommended ? 0.95 : 0.78,
          dashArray: r.isRecommended ? null : '8,5',
        })
          .bindPopup(
            `<div class="text-xs"><strong>${r.route_name}</strong><br/>Length: ${r.length_km} km<br/>Env. Burden: ${r.environmental_risk_score}/100 (${r.risk_level})</div>`
          )
          .addTo(group)
        r.route_coordinates.forEach((pt) => boundsPoints.push(pt))
      })
    }

    // 4. Primary route line + waypoint markers
    if (routeCoordinates && routeCoordinates.length >= 1) {
      routeCoordinates.forEach((pt, idx) => {
        boundsPoints.push(pt)
        L.circleMarker(pt, {
          radius: idx === 0 || idx === routeCoordinates.length - 1 ? 7 : 5,
          color: '#052e16',
          fillColor: idx === 0 ? '#22c55e' : idx === routeCoordinates.length - 1 ? '#dc2626' : '#ffffff',
          fillOpacity: 1,
          weight: 2,
        })
          .bindPopup(`Waypoint ${idx + 1}: [${pt[0]}, ${pt[1]}]`)
          .addTo(group)
      })
      if (routeCoordinates.length >= 2) {
        L.polyline(routeCoordinates, {
          color: '#14532d',
          weight: 5,
          opacity: 0.92,
        })
          .bindPopup('Proposed Infrastructure Alignment')
          .addTo(group)
      }
    }

    // 5. Climate vulnerable sections
    if (vulnerableSections && vulnerableSections.length > 0) {
      vulnerableSections.forEach((sec) => {
        if (!sec.midpoint) return
        const c =
          sec.status === 'Critical' ? '#dc2626' : sec.status === 'Watch' ? '#eab308' : '#16a34a'
        L.circleMarker(sec.midpoint, {
          radius: 9,
          color: c,
          fillColor: c,
          fillOpacity: 0.65,
          weight: 2,
        })
          .bindPopup(
            `<div class="text-xs"><strong>${sec.section}</strong><br/>Status: ${sec.status}<br/>Flood Exposure: ${sec.flood_exposure_index}/100<br/>Depth Rise: +${sec.estimated_inundation_depth_m} m</div>`
          )
          .addTo(group)
      })
    }

    // 6. Multi-project overview markers (Dashboard)
    if (projectMarkers && projectMarkers.length > 0) {
      projectMarkers.forEach((p) => {
        if (!p.route_coordinates || p.route_coordinates.length === 0) return
        const mid = p.route_coordinates[Math.floor(p.route_coordinates.length / 2)]
        boundsPoints.push(mid)
        const c =
          p.overall_risk === 'High' ? '#dc2626' : p.overall_risk === 'Medium' ? '#eab308' : '#16a34a'
        L.polyline(p.route_coordinates, { color: c, weight: 4, opacity: 0.85 }).addTo(group)
        L.circleMarker(mid, {
          radius: 8,
          color: '#052e16',
          fillColor: c,
          fillOpacity: 0.95,
          weight: 2,
        })
          .bindPopup(
            `<div class="text-xs"><strong>${p.name}</strong><br/>${p.location_name}<br/>Length: ${p.length_km} km | Risk: ${p.overall_risk}</div>`
          )
          .addTo(group)
      })
    }

    if (boundsPoints.length >= 2 && !interactiveDraw) {
      map.fitBounds(L.latLngBounds(boundsPoints), { padding: [30, 30], maxZoom: 13 })
    } else if (boundsPoints.length === 1 && !interactiveDraw) {
      map.setView(boundsPoints[0], zoom)
    }
  }, [
    routeCoordinates,
    corridorCoordinates,
    alternativeRoutes,
    geojsonLayers,
    activeLayerKeys,
    projectMarkers,
    vulnerableSections,
    interactiveDraw,
    zoom,
  ])

  return (
    <div
      ref={containerRef}
      style={{ height, width: '100%' }}
      className={`rounded-xl border border-emerald-200 shadow-inner overflow-hidden ${
        interactiveDraw ? 'cursor-crosshair' : ''
      }`}
    />
  )
}
