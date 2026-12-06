import React, { useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMap, useMapEvents } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { formatCategoryLabel } from '../utils/constants';

const userPinIcon = L.divIcon({
  className: 'custom-user-pin',
  html: `<div style="width:18px;height:18px;border-radius:9999px;background:#2563eb;border:3px solid #ffffff;box-shadow:0 2px 8px rgba(37,99,235,0.55);"></div>`,
  iconSize: [18, 18],
  iconAnchor: [9, 9],
});

const orgPinIcon = (selected = false) =>
  L.divIcon({
    className: 'custom-org-pin',
    html: `<div style="width:${selected ? 30 : 24}px;height:${selected ? 30 : 24}px;border-radius:9999px;background:${
      selected ? '#047857' : '#10b981'
    };border:3px solid #ffffff;box-shadow:0 3px 10px rgba(4,120,87,0.45);display:flex;align-items:center;justify-content:center;color:#fff;font-size:12px;font-weight:700;">♻</div>`,
    iconSize: [selected ? 30 : 24, selected ? 30 : 24],
    iconAnchor: [selected ? 15 : 12, selected ? 15 : 12],
  });

function MapViewportController({ center, zoom }) {
  const map = useMap();
  useEffect(() => {
    if (center && center[0] != null && center[1] != null) {
      map.flyTo(center, zoom || map.getZoom(), { duration: 0.6 });
    }
  }, [center, zoom, map]);
  return null;
}

function ClickHandler({ onMapClick }) {
  useMapEvents({
    click(e) {
      if (onMapClick) {
        onMapClick({ lat: Number(e.latlng.lat.toFixed(6)), lon: Number(e.latlng.lng.toFixed(6)) });
      }
    },
  });
  return null;
}

export default function LeafletMap({
  center = [12.9716, 77.5946],
  zoom = 12,
  userLocation = null,
  organizations = [],
  selectedOrgId = null,
  onSelectOrg = null,
  onRequestPickup = null,
  onMapClick = null,
  heightClass = 'h-96',
}) {
  const mapCenter = center && center[0] != null && center[1] != null ? center : [12.9716, 77.5946];

  return (
    <div className={`w-full ${heightClass} rounded-2xl overflow-hidden border border-slate-200 shadow-sm bg-slate-100`}>
      <MapContainer center={mapCenter} zoom={zoom} className="w-full h-full">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <MapViewportController center={mapCenter} zoom={zoom} />
        {onMapClick && <ClickHandler onMapClick={onMapClick} />}

        {userLocation && userLocation.lat != null && userLocation.lon != null && (
          <Marker position={[userLocation.lat, userLocation.lon]} icon={userPinIcon}>
            <Popup>
              <div className="text-xs">
                <p className="font-bold text-slate-900">{userLocation.label || 'Selected Location'}</p>
                <p className="text-slate-600">
                  {Number(userLocation.lat).toFixed(4)}, {Number(userLocation.lon).toFixed(4)}
                </p>
              </div>
            </Popup>
          </Marker>
        )}

        {organizations
          .filter((o) => o.latitude != null && o.longitude != null)
          .map((org) => {
            const isSelected = selectedOrgId === org.id;
            return (
              <Marker
                key={org.id}
                position={[org.latitude, org.longitude]}
                icon={orgPinIcon(isSelected)}
                eventHandlers={{
                  click: () => onSelectOrg && onSelectOrg(org),
                }}
              >
                <Popup>
                  <div className="min-w-[200px] text-xs space-y-1.5">
                    <div className="font-bold text-slate-900 text-sm">{org.company_name}</div>
                    <p className="text-slate-600">{org.address || `PIN ${org.service_area_pin}`}</p>
                    {org.distance_km != null && (
                      <p className="font-semibold text-emerald-700">{org.distance_km} km away</p>
                    )}
                    <div className="flex flex-wrap gap-1">
                      {(org.accepted_categories || []).slice(0, 4).map((c) => (
                        <span key={c} className="px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 text-[10px] font-medium">
                          {formatCategoryLabel(c)}
                        </span>
                      ))}
                    </div>
                    <div className="pt-1 flex items-center gap-2">
                      {org.google_maps_url && (
                        <a
                          href={org.google_maps_url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-blue-600 hover:underline font-medium"
                        >
                          Directions
                        </a>
                      )}
                      {onRequestPickup && (
                        <button
                          type="button"
                          onClick={() => onRequestPickup(org)}
                          className="ml-auto px-2 py-1 rounded bg-emerald-600 text-white font-semibold hover:bg-emerald-700"
                        >
                          Request Pickup
                        </button>
                      )}
                    </div>
                  </div>
                </Popup>
              </Marker>
            );
          })}
      </MapContainer>
    </div>
  );
}
