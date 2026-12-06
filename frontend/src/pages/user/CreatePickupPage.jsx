import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { LocateFixed, Upload, CheckCircle2, Send } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { pickupsAPI, organizationsAPI, categoriesAPI } from '../../services/api';
import { CATEGORY_LABELS, TIME_SLOTS, formatCategoryLabel } from '../../utils/constants';
import { useGeolocation } from '../../hooks/useGeolocation';
import LeafletMap from '../../components/LeafletMap';
import { ErrorAlert } from '../../components/LoadingState';

export default function CreatePickupPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const routeState = location.state || {};
  const { coords, locating, requestLocation, setManualLocation } = useGeolocation();

  const [categories, setCategories] = useState(Object.keys(CATEGORY_LABELS));
  const [orgs, setOrgs] = useState([]);
  const [uploadingPhoto, setUploadingPhoto] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const tomorrow = new Date(Date.now() + 86400000).toISOString().split('T')[0];

  const [form, setForm] = useState({
    item_category: routeState.category || 'battery',
    estimated_quantity: '1 unit',
    quantity_count: 1,
    approx_weight_kg: '',
    locality: 'Koramangala 4th Block',
    pin_code: user?.pin_code || '560034',
    address_line: user?.address || '',
    contact_phone: user?.phone || '',
    latitude: routeState.lat || user?.latitude || 12.9352,
    longitude: routeState.lon || user?.longitude || 77.6245,
    preferred_date: tomorrow,
    preferred_time: TIME_SLOTS[0],
    additional_instructions: '',
    preferred_organization_id: routeState.organizationId ? String(routeState.organizationId) : '',
    waste_item_id: routeState.scanId || null,
    photo_filename: routeState.photoFilename || '',
    photo_consent: Boolean(routeState.photoConsent || routeState.photoFilename),
  });

  useEffect(() => {
    categoriesAPI
      .list()
      .then(({ data }) => {
        if (Array.isArray(data) && data.length > 0) setCategories(data.map((c) => c.slug));
      })
      .catch(() => {});

    organizationsAPI
      .nearby({ lat: form.latitude, lon: form.longitude, limit: 30 })
      .then(({ data }) => setOrgs(data.organizations || []))
      .catch(() => {});
  }, [form.latitude, form.longitude]);

  useEffect(() => {
    if (!coords.isDefault) {
      setForm((prev) => ({
        ...prev,
        latitude: coords.lat,
        longitude: coords.lon,
      }));
    }
  }, [coords]);

  const handlePhotoUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingPhoto(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append('file', file);
      const { data } = await pickupsAPI.uploadPhoto(fd);
      setForm((prev) => ({
        ...prev,
        photo_filename: data.photo_filename,
        photo_consent: true,
      }));
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to upload waste photo.');
    } finally {
      setUploadingPhoto(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const payload = {
        item_category: form.item_category,
        estimated_quantity: form.estimated_quantity,
        quantity_count: Number(form.quantity_count) || 1,
        approx_weight_kg: form.approx_weight_kg ? Number(form.approx_weight_kg) : null,
        locality: form.locality,
        pin_code: form.pin_code,
        address_line: form.address_line,
        contact_phone: form.contact_phone,
        latitude: Number(form.latitude),
        longitude: Number(form.longitude),
        preferred_date: form.preferred_date,
        preferred_time: form.preferred_time,
        additional_instructions: form.additional_instructions || null,
        preferred_organization_id: form.preferred_organization_id
          ? Number(form.preferred_organization_id)
          : null,
        waste_item_id: form.waste_item_id || null,
        photo_consent: Boolean(form.photo_consent && form.photo_filename),
        photo_filename: form.photo_filename || null,
      };
      const { data } = await pickupsAPI.create(payload);
      navigate(`/user/pickups/${data.id}`);
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(Array.isArray(detail) ? detail.map((d) => d.msg).join(', ') : detail || 'Failed to submit pickup request.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">Request Doorstep Pickup</h1>
        <p className="text-sm text-slate-600">
          Your full street address and phone stay privacy-masked until an authorized organization accepts your request.
        </p>
      </div>

      {error && <ErrorAlert message={error} />}

      <form onSubmit={handleSubmit} className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Waste Category *</label>
              <select
                value={form.item_category}
                onChange={(e) => setForm({ ...form, item_category: e.target.value })}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm"
              >
                {categories.map((c) => (
                  <option key={c} value={c}>
                    {formatCategoryLabel(c)}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Preferred Organization</label>
              <select
                value={form.preferred_organization_id}
                onChange={(e) => setForm({ ...form, preferred_organization_id: e.target.value })}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm"
              >
                <option value="">Open Pool (Any Verified Org in Range)</option>
                {orgs.map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.company_name} ({o.distance_km} km)
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="sm:col-span-1">
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Item Count *</label>
              <input
                type="number"
                min={1}
                required
                value={form.quantity_count}
                onChange={(e) => setForm({ ...form, quantity_count: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm"
              />
            </div>
            <div className="sm:col-span-1">
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Quantity Label *</label>
              <input
                type="text"
                required
                value={form.estimated_quantity}
                onChange={(e) => setForm({ ...form, estimated_quantity: e.target.value })}
                placeholder="e.g. 2 laptop batteries"
                className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm"
              />
            </div>
            <div className="sm:col-span-1">
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Approx Weight (kg)</label>
              <input
                type="number"
                step="0.1"
                min="0.1"
                value={form.approx_weight_kg}
                onChange={(e) => setForm({ ...form, approx_weight_kg: e.target.value })}
                placeholder="Optional"
                className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Locality / Area *</label>
              <input
                type="text"
                required
                value={form.locality}
                onChange={(e) => setForm({ ...form, locality: e.target.value })}
                placeholder="e.g. Koramangala 4th Block"
                className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">6-Digit PIN Code *</label>
              <input
                type="text"
                required
                minLength={6}
                maxLength={6}
                value={form.pin_code}
                onChange={(e) => setForm({ ...form, pin_code: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">
              Full Pickup Address (Private until accepted) *
            </label>
            <textarea
              rows={2}
              required
              minLength={5}
              value={form.address_line}
              onChange={(e) => setForm({ ...form, address_line: e.target.value })}
              placeholder="House / Flat No, Street, Landmark"
              className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Contact Phone *</label>
              <input
                type="text"
                required
                minLength={7}
                value={form.contact_phone}
                onChange={(e) => setForm({ ...form, contact_phone: e.target.value })}
                placeholder="+91 98765 43210"
                className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Preferred Date *</label>
              <input
                type="date"
                required
                value={form.preferred_date}
                onChange={(e) => setForm({ ...form, preferred_date: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Preferred Time Slot *</label>
              <select
                value={form.preferred_time}
                onChange={(e) => setForm({ ...form, preferred_time: e.target.value })}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm"
              >
                {TIME_SLOTS.map((slot) => (
                  <option key={slot} value={slot}>
                    {slot}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">
              Waste Photo (Optional for Recycler Verification)
            </label>
            <div className="flex items-center gap-3 flex-wrap">
              <label className="cursor-pointer inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-300 hover:bg-slate-50 text-xs font-semibold text-slate-700">
                <Upload className="w-4 h-4 text-emerald-600" />
                {uploadingPhoto ? 'Uploading...' : form.photo_filename ? 'Replace Photo' : 'Attach Waste Photo'}
                <input
                  type="file"
                  accept=".jpg,.jpeg,.png,.webp"
                  onChange={handlePhotoUpload}
                  className="hidden"
                />
              </label>
              {form.photo_filename && (
                <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700">
                  <CheckCircle2 className="w-4 h-4" /> Photo attached ({form.photo_filename})
                </span>
              )}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Additional Instructions</label>
            <textarea
              rows={2}
              value={form.additional_instructions}
              onChange={(e) => setForm({ ...form, additional_instructions: e.target.value })}
              placeholder="Any gate pass notes, battery condition warnings, or floor instructions"
              className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full inline-flex items-center justify-center gap-2 py-3 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white font-semibold text-sm shadow-sm"
          >
            <Send className="w-4 h-4" />
            {submitting ? 'Submitting Pickup Request...' : 'Submit Doorstep Pickup Request'}
          </button>
        </div>

        {/* Right: Pin Pickup Location on Leaflet Map */}
        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="font-bold text-sm text-slate-900">Pin Pickup Coordinates</h2>
              <p className="text-xs text-slate-500">Click anywhere on the map or use GPS.</p>
            </div>
            <button
              type="button"
              onClick={requestLocation}
              disabled={locating}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-50 text-emerald-800 border border-emerald-200 text-xs font-semibold"
            >
              <LocateFixed className="w-3.5 h-3.5" />
              {locating ? 'Locating...' : 'Use GPS'}
            </button>
          </div>

          <LeafletMap
            center={[Number(form.latitude), Number(form.longitude)]}
            zoom={13}
            userLocation={{ lat: Number(form.latitude), lon: Number(form.longitude), label: 'Pickup Pin' }}
            organizations={orgs}
            onMapClick={({ lat, lon }) => {
              setManualLocation(lat, lon, 'Pinned Pickup Address');
              setForm((prev) => ({ ...prev, latitude: lat, longitude: lon }));
            }}
            heightClass="h-72"
          />

          <div className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Latitude</label>
              <input
                type="number"
                step="0.0001"
                value={form.latitude}
                onChange={(e) => setForm({ ...form, latitude: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs font-mono"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Longitude</label>
              <input
                type="number"
                step="0.0001"
                value={form.longitude}
                onChange={(e) => setForm({ ...form, longitude: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs font-mono"
              />
            </div>
          </div>
        </div>
      </form>
    </div>
  );
}
