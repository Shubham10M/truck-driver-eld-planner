import { useEffect, useMemo } from 'react'
import { MapContainer, TileLayer, Polyline, Marker, Popup, useMap } from 'react-leaflet'
import L from 'leaflet'

const STOP_COLORS = {
  pickup: '#3b82f6',
  dropoff: '#10b981',
  rest: '#a855f7',
  break: '#f59e0b',
  fuel: '#f97316',
  restart: '#ef4444',
}

const LEGEND_ITEMS = [
  { key: 'start', label: 'Start', color: '#0f172a' },
  { key: 'pickup', label: 'Pickup', color: STOP_COLORS.pickup },
  { key: 'dropoff', label: 'Drop-off', color: STOP_COLORS.dropoff },
  { key: 'break', label: '30-min break', color: STOP_COLORS.break },
  { key: 'rest', label: '10-hr rest', color: STOP_COLORS.rest },
  { key: 'fuel', label: 'Fuel stop', color: STOP_COLORS.fuel },
  { key: 'restart', label: '34-hr restart', color: STOP_COLORS.restart },
]

function makeIcon(color, size = 14) {
  return L.divIcon({
    className: '',
    html: `<div style="width:${size}px;height:${size}px;border-radius:9999px;background:${color};border:2px solid white;box-shadow:0 1px 3px rgba(0,0,0,0.5)"></div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  })
}

function FitBounds({ positions }) {
  const map = useMap()
  useEffect(() => {
    if (positions.length > 0) {
      map.fitBounds(positions, { padding: [30, 30] })
    }
  }, [positions, map])
  return null
}

export default function RouteMap({ route, stops, locations }) {
  const positions = route?.geometry || []

  const startIcon = useMemo(() => makeIcon('#0f172a', 16), [])
  const stopIcons = useMemo(() => {
    const cache = {}
    Object.entries(STOP_COLORS).forEach(([type, color]) => {
      cache[type] = makeIcon(color)
    })
    return cache
  }, [])

  if (!positions.length) return null

  return (
    <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      <MapContainer center={positions[0]} zoom={6} style={{ height: '420px', width: '100%' }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <Polyline positions={positions} pathOptions={{ color: '#2563eb', weight: 4 }} />
        <FitBounds positions={positions} />

        {locations?.current && (
          <Marker position={[locations.current.lat, locations.current.lng]} icon={startIcon}>
            <Popup>Start: {locations.current.display_name}</Popup>
          </Marker>
        )}

        {stops.map((stop, i) => (
          <Marker
            key={i}
            position={[stop.lat, stop.lng]}
            icon={stopIcons[stop.type] || stopIcons.pickup}
          >
            <Popup>
              <strong>{stop.label}</strong>
              <br />
              {new Date(stop.arrival).toLocaleString()}
            </Popup>
          </Marker>
        ))}
      </MapContainer>

      <div className="flex flex-wrap gap-x-4 gap-y-2 border-t border-slate-100 px-4 py-3 text-xs text-slate-600">
        {LEGEND_ITEMS.map((item) => (
          <span key={item.key} className="flex items-center gap-1.5">
            <span
              className="h-2.5 w-2.5 rounded-full"
              style={{ backgroundColor: item.color }}
            />
            {item.label}
          </span>
        ))}
      </div>
    </div>
  )
}
