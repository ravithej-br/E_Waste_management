import React, { useEffect, useMemo, useRef, useState } from 'react';
import { MapContainer, Marker, TileLayer, useMap, useMapEvents } from 'react-leaflet';
import L from 'leaflet';
import { Crosshair, MapPin, Search, LoaderCircle } from 'lucide-react';
import 'leaflet/dist/leaflet.css';

const DEFAULT_CENTER = [13.0285, 77.5197];
const GEOCODING_URL = 'https://nominatim.openstreetmap.org';

const selectedMarker = L.divIcon({
  className: 'ecoscan-location-marker',
  html: '<div style="width:22px;height:22px;border:4px solid white;border-radius:50% 50% 50% 0;background:#059669;transform:rotate(-45deg);box-shadow:0 2px 8px rgba(0,0,0,.35)"></div>',
  iconSize: [22, 22],
  iconAnchor: [11, 22],
});

function MapClickHandler({ onSelect }) {
  useMapEvents({
    click(event) {
      onSelect(event.latlng.lat, event.latlng.lng);
    },
  });
  return null;
}

function MapCenter({ position }) {
  const map = useMap();
  useEffect(() => {
    map.flyTo(position, Math.max(map.getZoom(), 15), { duration: 0.6 });
  }, [map, position]);
  return null;
}

export default function OrganizationLocationPicker({ latitude, longitude, address = '', onChange }) {
  const initialPosition = useMemo(() => {
    const valid = Number.isFinite(latitude) && Number.isFinite(longitude)
      && Math.abs(latitude) <= 90 && Math.abs(longitude) <= 180;
    return valid ? [latitude, longitude] : DEFAULT_CENTER;
  }, []);
  const [position, setPosition] = useState(initialPosition);
  const [query, setQuery] = useState('');
  const [searching, setSearching] = useState(false);
  const [locating, setLocating] = useState(false);
  const [message, setMessage] = useState('');
  const [results, setResults] = useState([]);
  const [selectedAddress, setSelectedAddress] = useState(address);
  const lastResolvedAddress = useRef(address.trim());
  const requestId = useRef(0);

  const selectPosition = (lat, lng, nextAddress = '') => {
    const next = [Number(lat), Number(lng)];
    setPosition(next);
    if (nextAddress) {
      lastResolvedAddress.current = nextAddress.trim();
      setSelectedAddress(nextAddress);
    }
    setMessage('');
    setResults([]);
    onChange({ latitude: next[0], longitude: next[1], ...(nextAddress ? { address: nextAddress } : {}) });
  };

  const reverseGeocode = async (lat, lng) => {
    try {
      const params = new URLSearchParams({
        lat: String(lat),
        lon: String(lng),
        format: 'jsonv2',
        zoom: '18',
        addressdetails: '1',
      });
      const response = await fetch(`${GEOCODING_URL}/reverse?${params.toString()}`, {
        headers: { Accept: 'application/json' },
      });
      if (!response.ok) return '';
      const data = await response.json();
      return data.display_name || '';
    } catch {
      return '';
    }
  };

  // When the user types a facility address, resolve it and move the map marker.
  useEffect(() => {
    const value = address.trim();
    if (!value || value === lastResolvedAddress.current) return undefined;

    const controller = new AbortController();
    const currentRequest = ++requestId.current;
    const timer = setTimeout(async () => {
      setSearching(true);
      setMessage('');
      try {
        const params = new URLSearchParams({
          q: value.includes('Bengaluru') ? value : `${value}, Bengaluru, Karnataka, India`,
          format: 'jsonv2',
          limit: '1',
          countrycodes: 'in',
          addressdetails: '1',
        });
        const response = await fetch(`${GEOCODING_URL}/search?${params.toString()}`, {
          headers: { Accept: 'application/json' },
          signal: controller.signal,
        });
        if (!response.ok) throw new Error('Address lookup is temporarily unavailable. You can use Search or select the map.');
        const matches = await response.json();
        if (currentRequest !== requestId.current) return;
        if (matches.length) {
          const match = matches[0];
          const displayAddress = match.display_name || value;
          lastResolvedAddress.current = value;
          setSelectedAddress(displayAddress);
          setPosition([Number(match.lat), Number(match.lon)]);
          onChange({ latitude: Number(match.lat), longitude: Number(match.lon), address: value });
        } else {
          setMessage('Address not found yet. Add the locality or PIN code, or use the map search.');
        }
      } catch (error) {
        if (error.name !== 'AbortError') setMessage(error.message || 'Could not locate this address.');
      } finally {
        if (currentRequest === requestId.current) setSearching(false);
      }
    }, 1200);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [address, onChange]);

  const chooseSearchResult = (result) => {
    const displayAddress = result.display_name || query.trim();
    selectPosition(Number(result.lat), Number(result.lon), displayAddress);
    setQuery(displayAddress);
  };

  const searchLocation = async (event) => {
    event.preventDefault();
    const value = query.trim();
    if (!value) {
      setMessage('Enter an address, locality or PIN code to search.');
      return;
    }
    setSearching(true);
    setMessage('');
    setResults([]);
    try {
      const params = new URLSearchParams({
        q: value.includes('Bengaluru') ? value : `${value}, Bengaluru, Karnataka, India`,
        format: 'jsonv2',
        limit: '5',
        countrycodes: 'in',
        addressdetails: '1',
      });
      const response = await fetch(`${GEOCODING_URL}/search?${params.toString()}`, {
        headers: { Accept: 'application/json' },
      });
      if (!response.ok) throw new Error('Location search is temporarily unavailable. Please try again.');
      const matches = await response.json();
      if (!matches.length) {
        setMessage('No matching location found. Try adding a locality or PIN code.');
        return;
      }
      if (matches.length === 1) chooseSearchResult(matches[0]);
      else setResults(matches);
    } catch (error) {
      setMessage(error.message || 'Could not search for this location. You can select it on the map.');
    } finally {
      setSearching(false);
    }
  };

  const selectMapPoint = async (lat, lng) => {
    setPosition([lat, lng]);
    setMessage('');
    const displayAddress = await reverseGeocode(lat, lng);
    if (displayAddress) {
      lastResolvedAddress.current = displayAddress;
      setSelectedAddress(displayAddress);
      onChange({ latitude: lat, longitude: lng, address: displayAddress });
    } else {
      onChange({ latitude: lat, longitude: lng });
      setMessage('Location selected. Address lookup failed; you can enter the facility address manually.');
    }
  };

  const useCurrentLocation = () => {
    if (!navigator.geolocation) {
      setMessage('Your browser does not support location access. Select the location on the map.');
      return;
    }
    setLocating(true);
    setMessage('');
    navigator.geolocation.getCurrentPosition(
      async (result) => {
        await selectMapPoint(result.coords.latitude, result.coords.longitude);
        setLocating(false);
      },
      (error) => {
        setMessage(error.code === error.PERMISSION_DENIED
          ? 'Location permission was denied. Allow location access or select the map manually.'
          : 'Could not get your current location. Please select it on the map.');
        setLocating(false);
      },
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 },
    );
  };

  return (
    <section className="space-y-3">
      <div>
        <h3 className="text-sm font-semibold text-slate-800">Select facility location</h3>
        <p className="mt-1 text-xs text-slate-500">Enter the facility address above to move the map automatically, search for a place, use your current location, or click the map.</p>
      </div>

      <form onSubmit={searchLocation} className="flex flex-col gap-2 sm:flex-row">
        <div className="relative min-w-0 flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search address, locality or PIN code"
            aria-label="Search facility location"
            className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-9 pr-3 text-sm outline-none focus:border-emerald-600 focus:ring-2 focus:ring-emerald-100"
          />
        </div>
        <button type="submit" disabled={searching} className="inline-flex items-center justify-center gap-2 rounded-xl bg-forest-900 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-60">
          {searching ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
          Search
        </button>
        <button type="button" onClick={useCurrentLocation} disabled={locating} className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60">
          {locating ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <Crosshair className="h-4 w-4" />}
          My location
        </button>
      </form>

      {results.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm" role="listbox" aria-label="Location search results">
          {results.map((result) => (
            <button
              key={result.place_id}
              type="button"
              onClick={() => chooseSearchResult(result)}
              className="flex w-full items-start gap-2 border-b border-slate-100 px-3 py-2.5 text-left text-xs text-slate-700 last:border-b-0 hover:bg-emerald-50"
            >
              <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
              <span>{result.display_name}</span>
            </button>
          ))}
        </div>
      )}

      <div className="overflow-hidden rounded-2xl border border-slate-200">
        <MapContainer center={position} zoom={13} scrollWheelZoom className="z-0 h-[320px] w-full">
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <MapCenter position={position} />
          <MapClickHandler onSelect={selectMapPoint} />
          <Marker
            position={position}
            icon={selectedMarker}
            draggable
            eventHandlers={{
              dragend(event) {
                const point = event.target.getLatLng();
                selectMapPoint(point.lat, point.lng);
              },
            }}
          />
        </MapContainer>
      </div>

      <div className="flex items-start gap-2 rounded-xl bg-emerald-50 p-3">
        <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
        <div className="min-w-0">
          <p className="text-xs font-semibold text-emerald-900">Selected coordinates</p>
          <p className="mt-0.5 break-all text-xs text-emerald-800">{position[0].toFixed(6)}, {position[1].toFixed(6)}</p>
          {selectedAddress && <p className="mt-1 text-xs text-emerald-800">{selectedAddress}</p>}
        </div>
      </div>
      {message && <p role="status" className="text-xs text-rose-700">{message}</p>}
    </section>
  );
}
