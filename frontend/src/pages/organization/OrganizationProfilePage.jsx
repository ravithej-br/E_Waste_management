import React, { useEffect, useState } from 'react';
import { Save, CheckCircle2 } from 'lucide-react';
import { organizationsAPI } from '../../services/api';
import { CATEGORY_LABELS } from '../../utils/constants';
import { VerificationBadge } from '../../components/StatusBadge';
import LeafletMap from '../../components/LeafletMap';
import { LoadingSpinner, ErrorAlert } from '../../components/LoadingState';

const ALL_CATEGORIES = Object.keys(CATEGORY_LABELS);

export default function OrganizationProfilePage() {
  const [form, setForm] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    organizationsAPI
      .me()
      .then(({ data }) => {
        const org = data.organization;
        setForm({
          company_name: org.company_name || '',
          auth_number: org.auth_number || '',
          issuing_authority: org.issuing_authority || 'KSPCB',
          address: org.address || '',
          city: org.city || 'Bengaluru',
          service_area_pin: org.service_area_pin || '',
          service_radius_km: org.service_radius_km || 15,
          latitude: org.latitude || 12.9716,
          longitude: org.longitude || 77.5946,
          contact_phone: org.contact_phone || '',
          contact_email: org.contact_email || '',
          website: org.website || '',
          description: org.description || '',
          accepted_categories: org.accepted_categories || [],
          approval_status: org.approval_status,
          is_demo_sample: org.is_demo_sample,
        });
      })
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load organization profile.'))
      .finally(() => setLoading(false));
  }, []);

  const toggleCat = (slug) => {
    setForm((prev) => {
      const exists = prev.accepted_categories.includes(slug);
      return {
        ...prev,
        accepted_categories: exists
          ? prev.accepted_categories.filter((c) => c !== slug)
          : [...prev.accepted_categories, slug],
      };
    });
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    setError(null);
    try {
      await organizationsAPI.updateMe({
        company_name: form.company_name,
        auth_number: form.auth_number,
        issuing_authority: form.issuing_authority,
        address: form.address,
        city: form.city,
        service_area_pin: form.service_area_pin,
        service_radius_km: Number(form.service_radius_km),
        latitude: Number(form.latitude),
        longitude: Number(form.longitude),
        contact_phone: form.contact_phone,
        contact_email: form.contact_email || null,
        website: form.website || null,
        description: form.description || null,
        accepted_categories: form.accepted_categories,
      });
      setSaved(true);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to update organization profile.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingSpinner message="Loading organization profile..." />;
  if (!form) return <ErrorAlert message={error || 'Profile unavailable'} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Organization Profile & Facility Location</h1>
          <p className="text-sm text-slate-600">Keep facility coordinates, accepted categories, and contact info accurate.</p>
        </div>
        <VerificationBadge status={form.approval_status} isDemoSample={form.is_demo_sample} />
      </div>

      {error && <ErrorAlert message={error} />}
      {saved && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3.5 text-sm text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600" /> Organization profile saved.
        </div>
      )}

      <form onSubmit={handleSave} className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Organization Name</label>
              <input
                type="text"
                required
                value={form.company_name}
                onChange={(e) => setForm({ ...form, company_name: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Authorization Number</label>
              <input
                type="text"
                required
                value={form.auth_number}
                onChange={(e) => setForm({ ...form, auth_number: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Facility Address</label>
            <textarea
              rows={2}
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">City</label>
              <input
                type="text"
                value={form.city}
                onChange={(e) => setForm({ ...form, city: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">PIN Code</label>
              <input
                type="text"
                maxLength={6}
                value={form.service_area_pin}
                onChange={(e) => setForm({ ...form, service_area_pin: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Radius (km)</label>
              <input
                type="number"
                min={1}
                max={100}
                value={form.service_radius_km}
                onChange={(e) => setForm({ ...form, service_radius_km: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Contact Phone</label>
              <input
                type="text"
                value={form.contact_phone}
                onChange={(e) => setForm({ ...form, contact_phone: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Contact Email</label>
              <input
                type="email"
                value={form.contact_email}
                onChange={(e) => setForm({ ...form, contact_email: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 mb-2">Accepted E-Waste Categories</label>
            <div className="flex flex-wrap gap-2">
              {ALL_CATEGORIES.map((cat) => {
                const active = form.accepted_categories.includes(cat);
                return (
                  <button
                    key={cat}
                    type="button"
                    onClick={() => toggleCat(cat)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold border ${
                      active ? 'bg-emerald-600 text-white border-emerald-600' : 'bg-slate-50 text-slate-700 border-slate-300'
                    }`}
                  >
                    {CATEGORY_LABELS[cat]}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Description</label>
            <textarea
              rows={2}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-forest-900 hover:bg-forest-800 text-white text-sm font-semibold"
          >
            <Save className="w-4 h-4" />
            {saving ? 'Saving...' : 'Save Organization Profile'}
          </button>
        </div>

        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
          <h2 className="font-bold text-sm text-slate-900">Click Map to Update Facility Coordinates</h2>
          <LeafletMap
            center={[Number(form.latitude), Number(form.longitude)]}
            zoom={13}
            userLocation={{ lat: Number(form.latitude), lon: Number(form.longitude), label: form.company_name }}
            onMapClick={({ lat, lon }) => setForm((prev) => ({ ...prev, latitude: lat, longitude: lon }))}
            heightClass="h-80"
          />
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Latitude</label>
              <input
                type="number"
                step="0.0001"
                value={form.latitude}
                onChange={(e) => setForm({ ...form, latitude: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Longitude</label>
              <input
                type="number"
                step="0.0001"
                value={form.longitude}
                onChange={(e) => setForm({ ...form, longitude: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 font-mono"
              />
            </div>
          </div>
        </div>
      </form>
    </div>
  );
}
