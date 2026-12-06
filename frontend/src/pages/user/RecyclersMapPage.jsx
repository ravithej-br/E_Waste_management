import React, { useEffect, useState, useCallback } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  MapPin,
  Search,
  Navigation,
  Phone,
  Mail,
  ExternalLink,
  PackagePlus,
  LocateFixed,
} from 'lucide-react';
import { organizationsAPI, geoAPI, categoriesAPI } from '../../services/api';
import { useGeolocation } from '../../hooks/useGeolocation';
import { BENGALURU_LOCALITIES, CATEGORY_LABELS, formatCategoryLabel } from '../../utils/constants';
import LeafletMap from '../../components/LeafletMap';
import { VerificationBadge } from '../../components/StatusBadge';
import { LoadingSpinner, ErrorAlert, EmptyState } from '../../components/LoadingState';

export default function RecyclersMapPage() {
  const [searchParams] = useSearchParams();
  const initialCat = searchParams.get('category') || 'all';
  const navigate = useNavigate();

  const { coords, locating, permissionDenied, geoError, requestLocation, setManualLocation } =
    useGeolocation();

  const [category, setCategory] = useState(initialCat);
  const [searchQuery, setSearchQuery] = useState('');
  const [addressInput, setAddressInput] = useState('');
  const [geocoding, setGeocoding] = useState(false);
  const [geocodeMsg, setGeocodeMsg] = useState(null);
  const [orgs, setOrgs] = useState([]);
  const [categories, setCategories] = useState(Object.keys(CATEGORY_LABELS));
  const [selectedOrg, setSelectedOrg] = useState(null);
  const [mapCenter, setMapCenter] = useState([coords.lat, coords.lon]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    categoriesAPI
      .list()
      .then(({ data }) => {
        if (Array.isArray(data) && data.length > 0) {
          setCategories(data.map((c) => c.slug));
        }
      })
      .catch(() => {});
    // Attempt automatic browser location once on mount
    requestLocation();
  }, [requestLocation]);

  const fetchNearby = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const { data } = await organizationsAPI.nearby({
        lat: coords.lat,
        lon: coords.lon,
        category: category === 'all' ? undefined : category,
        search: searchQuery.trim() || undefined,
        limit: 25,
      });
      setOrgs(data.organizations || []);
      setMapCenter([coords.lat, coords.lon]);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load nearby verified organizations.');
    } finally {
      setLoading(false);
    }
  }, [coords.lat, coords.lon, category, searchQuery]);

  useEffect(() => {
    fetchNearby();
  }, [fetchNearby]);

  const handleManualGeocode = async (e) => {
    e.preventDefault();
    if (!addressInput.trim()) return;
    setGeocoding(true);
    setGeocodeMsg(null);
    try {
      const { data } = await geoAPI.geocode(addressInput.trim());
      if (data.results && data.results.length > 0) {
        const first = data.results[0];
        setManualLocation(first.latitude, first.longitude, first.display_name);
        setMapCenter([first.latitude, first.longitude]);
        setGeocodeMsg(`Location set to: ${first.display_name}`);
      } else {
        setGeocodeMsg('No matching coordinates found. Try a Bengaluru PIN code (e.g. 560034) or area name.');
      }
    } catch {
      setGeocodeMsg('Geocoding lookup failed. Please select a locality preset below.');
    } finally {
      setGeocoding(false);
    }
  };

  const handleViewOnMap = (org) => {
    setSelectedOrg(org);
    if (org.latitude != null && org.longitude != null) {
      setMapCenter([org.latitude, org.longitude]);
    }
  };

  const handleRequestPickup = (org) => {
    navigate('/user/pickups/new', {
      state: {
        organizationId: org.id,
        organizationName: org.company_name,
        category: category !== 'all' ? category : org.accepted_categories?.[0] || 'battery',
        lat: coords.lat,
        lon: coords.lon,
      },
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Verified Recycling Centers & Map</h1>
          <p className="text-sm text-slate-600">
            Discover admin-verified e-waste organizations sorted by Haversine distance from your location.
          </p>
        </div>
        <button
          type="button"
          onClick={requestLocation}
          disabled={locating}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold shadow-sm shrink-0"
        >
          <LocateFixed className="w-4 h-4" />
          {locating ? 'Detecting GPS...' : 'Use My GPS Location'}
        </button>
      </div>

      {/* Location Permission / Manual Entry Bar */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm space-y-3">
        {(permissionDenied || geoError) && (
          <div className="rounded-xl bg-amber-50 border border-amber-200 px-3.5 py-2.5 text-xs text-amber-800">
            {geoError}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-3 items-center">
          <form onSubmit={handleManualGeocode} className="lg:col-span-5 flex gap-2">
            <input
              type="text"
              value={addressInput}
              onChange={(e) => setAddressInput(e.target.value)}
              placeholder="Enter Bengaluru area or PIN (e.g. Koramangala or 560034)"
              className="flex-1 rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={geocoding}
              className="px-4 py-2 rounded-xl bg-forest-900 hover:bg-forest-800 text-white text-xs font-semibold shrink-0"
            >
              {geocoding ? 'Finding...' : 'Set Area'}
            </button>
          </form>

          <div className="lg:col-span-4 relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search organization name..."
              className="w-full rounded-xl border border-slate-300 pl-9 pr-3.5 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
            />
          </div>

          <div className="lg:col-span-3">
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="all">All E-Waste Categories</option>
              {categories.map((c) => (
                <option key={c} value={c}>
                  {formatCategoryLabel(c)}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-1.5 text-xs">
          <span className="text-slate-500 font-medium mr-1">Quick Area:</span>
          {BENGALURU_LOCALITIES.slice(0, 6).map((loc) => (
            <button
              key={loc.pin}
              type="button"
              onClick={() => {
                setManualLocation(loc.lat, loc.lon, loc.label);
                setMapCenter([loc.lat, loc.lon]);
              }}
              className="px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-emerald-50 hover:text-emerald-800 text-slate-700 font-medium transition-colors"
            >
              {loc.label.split(' ')[0]} ({loc.pin})
            </button>
          ))}
        </div>
        {geocodeMsg && <p className="text-xs text-emerald-700 font-medium">{geocodeMsg}</p>}
      </div>

      {error && <ErrorAlert message={error} onRetry={fetchNearby} />}

      {/* Map + Organization Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-6 space-y-2 lg:sticky lg:top-20">
          <LeafletMap
            center={mapCenter}
            zoom={12}
            userLocation={coords}
            organizations={orgs}
            selectedOrgId={selectedOrg?.id}
            onSelectOrg={(org) => setSelectedOrg(org)}
            onRequestPickup={handleRequestPickup}
            heightClass="h-[460px]"
          />
          <p className="text-xs text-slate-500">
            Blue pin: {coords.label} ({coords.lat.toFixed(4)}, {coords.lon.toFixed(4)}) • Green pins: Admin-verified recycling organizations
          </p>
        </div>

        <div className="lg:col-span-6 space-y-4">
          {loading ? (
            <LoadingSpinner message="Finding nearby verified recyclers..." />
          ) : orgs.length === 0 ? (
            <EmptyState
              title="No matching verified organizations found"
              description="Try clearing your search term or selecting 'All E-Waste Categories'."
            />
          ) : (
            orgs.map((org) => {
              const isSelected = selectedOrg?.id === org.id;
              return (
                <div
                  key={org.id}
                  className={`rounded-2xl bg-white border p-5 shadow-sm transition-all space-y-3 ${
                    isSelected ? 'border-emerald-500 ring-2 ring-emerald-200' : 'border-slate-200'
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h3 className="font-bold text-base text-slate-900">{org.company_name}</h3>
                      <p className="text-xs text-slate-600 mt-0.5 flex items-start gap-1">
                        <MapPin className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                        <span>{org.address || `${org.city} - ${org.service_area_pin}`}</span>
                      </p>
                    </div>
                    {org.distance_km != null && (
                      <span className="px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 text-xs font-bold shrink-0">
                        {org.distance_km} km
                      </span>
                    )}
                  </div>

                  <div className="flex items-center justify-between flex-wrap gap-2">
                    <VerificationBadge status={org.approval_status} isDemoSample={org.is_demo_sample} />
                    <span className="text-[11px] font-mono text-slate-500">
                      {org.issuing_authority}: {org.auth_number}
                    </span>
                  </div>

                  <div className="flex flex-wrap gap-1.5">
                    {(org.accepted_categories || []).map((cat) => (
                      <span
                        key={cat}
                        className="px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 text-[11px] font-medium"
                      >
                        {formatCategoryLabel(cat)}
                      </span>
                    ))}
                  </div>

                  <div className="flex flex-wrap gap-4 text-xs text-slate-600 pt-1">
                    {org.contact_phone && (
                      <span className="inline-flex items-center gap-1">
                        <Phone className="w-3.5 h-3.5 text-slate-400" /> {org.contact_phone}
                      </span>
                    )}
                    {org.contact_email && (
                      <span className="inline-flex items-center gap-1">
                        <Mail className="w-3.5 h-3.5 text-slate-400" /> {org.contact_email}
                      </span>
                    )}
                  </div>

                  <div className="pt-2 border-t border-slate-100 flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => handleViewOnMap(org)}
                      className="px-3 py-2 rounded-xl border border-slate-300 hover:bg-slate-50 text-xs font-semibold text-slate-700 inline-flex items-center gap-1.5"
                    >
                      <MapPin className="w-3.5 h-3.5" /> View on Map
                    </button>
                    {org.google_maps_url && (
                      <a
                        href={org.google_maps_url}
                        target="_blank"
                        rel="noreferrer"
                        className="px-3 py-2 rounded-xl border border-slate-300 hover:bg-slate-50 text-xs font-semibold text-slate-700 inline-flex items-center gap-1.5"
                      >
                        <Navigation className="w-3.5 h-3.5" /> Get Directions
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                    <button
                      type="button"
                      onClick={() => handleRequestPickup(org)}
                      className="ml-auto px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold inline-flex items-center gap-1.5"
                    >
                      <PackagePlus className="w-3.5 h-3.5" /> Request Pickup
                    </button>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}
