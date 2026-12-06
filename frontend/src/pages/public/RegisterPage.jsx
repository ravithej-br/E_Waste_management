import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { UserPlus, Building2, AlertCircle, MapPin } from 'lucide-react';
import { useAuth, getDashboardPathForRole } from '../../context/AuthContext';
import { BENGALURU_LOCALITIES, CATEGORY_LABELS } from '../../utils/constants';

const MODEL_CATEGORIES = Object.keys(CATEGORY_LABELS);

export default function RegisterPage() {
  const [searchParams] = useSearchParams();
  const initialRole = searchParams.get('role') === 'organization' ? 'organization' : 'user';
  const [roleType, setRoleType] = useState(initialRole);
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    full_name: '',
    username: '',
    email: '',
    password: '',
    phone: '',
    address: '',
    city: 'Bengaluru',
    pin_code: '560034',
    company_name: '',
    auth_number: '',
    issuing_authority: 'KSPCB',
    service_area_pin: '560058',
    service_radius_km: 15,
    latitude: 13.0285,
    longitude: 77.5197,
    website: '',
    description: '',
    accepted_categories: ['battery', 'mobile_phone', 'pcb'],
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const toggleCategory = (cat) => {
    setForm((prev) => {
      const exists = prev.accepted_categories.includes(cat);
      const next = exists
        ? prev.accepted_categories.filter((c) => c !== cat)
        : [...prev.accepted_categories, cat];
      return { ...prev, accepted_categories: next };
    });
  };

  const applyLocalityPreset = (pin) => {
    const found = BENGALURU_LOCALITIES.find((l) => l.pin === pin);
    if (found) {
      setForm((prev) => ({
        ...prev,
        service_area_pin: found.pin,
        latitude: found.lat,
        longitude: found.lon,
      }));
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    if (roleType === 'organization' && form.accepted_categories.length === 0) {
      setError('Select at least one accepted e-waste category.');
      return;
    }
    setSubmitting(true);
    try {
      const payload =
        roleType === 'user'
          ? {
              role: 'user',
              full_name: form.full_name,
              username: form.username || undefined,
              email: form.email,
              password: form.password,
              phone: form.phone || undefined,
              address: form.address || undefined,
              city: form.city,
              pin_code: form.pin_code || undefined,
            }
          : {
              role: 'organization',
              full_name: form.full_name,
              username: form.username || undefined,
              email: form.email,
              password: form.password,
              phone: form.phone || undefined,
              address: form.address || undefined,
              city: form.city,
              company_name: form.company_name,
              auth_number: form.auth_number,
              issuing_authority: form.issuing_authority,
              service_area_pin: form.service_area_pin,
              service_radius_km: Number(form.service_radius_km),
              latitude: Number(form.latitude),
              longitude: Number(form.longitude),
              website: form.website || undefined,
              description: form.description || undefined,
              accepted_categories: form.accepted_categories,
            };

      const profile = await register(payload);
      navigate(getDashboardPathForRole(profile.role), { replace: true });
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(Array.isArray(detail) ? detail.map((d) => d.msg).join(', ') : detail || 'Registration failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-12">
      <div className="bg-white rounded-3xl border border-slate-200 p-7 sm:p-9 shadow-sm">
        <div className="mb-6">
          <h1 className="text-2xl font-extrabold text-slate-900">Create Your EcoScan Account</h1>
          <p className="text-sm text-slate-600 mt-1">
            Register as a Citizen to scan & recycle e-waste, or as a Recycling Organization awaiting admin verification.
          </p>
        </div>

        {/* Role Selector */}
        <div className="grid grid-cols-2 gap-3 p-1.5 rounded-2xl bg-slate-100 mb-6">
          <button
            type="button"
            onClick={() => setRoleType('user')}
            className={`flex items-center justify-center gap-2 py-2.5 rounded-xl text-sm font-semibold transition-all ${
              roleType === 'user' ? 'bg-white text-forest-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <UserPlus className="w-4 h-4" />
            Citizen / Individual
          </button>
          <button
            type="button"
            onClick={() => setRoleType('organization')}
            className={`flex items-center justify-center gap-2 py-2.5 rounded-xl text-sm font-semibold transition-all ${
              roleType === 'organization' ? 'bg-white text-forest-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <Building2 className="w-4 h-4" />
            Recycling Organization
          </button>
        </div>

        {error && (
          <div className="mb-5 rounded-xl bg-rose-50 border border-rose-200 p-3.5 flex items-start gap-2.5 text-sm text-rose-800">
            <AlertCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Full Name *</label>
              <input
                type="text"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                placeholder="e.g. Aarav Nair"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Username *</label>
              <input
                type="text"
                required
                minLength={3}
                value={form.username}
                onChange={(e) => setForm({ ...form, username: e.target.value })}
                placeholder="e.g. aarav_n"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Email *</label>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                placeholder="you@example.com"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Phone</label>
              <input
                type="text"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                placeholder="+91 98765 43210"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Password (min 6 chars) *</label>
              <input
                type="password"
                required
                minLength={6}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">City</label>
              <input
                type="text"
                value={form.city}
                onChange={(e) => setForm({ ...form, city: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
              />
            </div>
          </div>

          {roleType === 'organization' && (
            <div className="pt-4 border-t border-slate-200 space-y-4">
              <div className="rounded-xl bg-amber-50 border border-amber-200 p-3 text-xs text-amber-800">
                Organization accounts start as <strong>Pending Verification</strong> and require Administrator approval before appearing in public discovery or accepting pickups.
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Organization Name *</label>
                  <input
                    type="text"
                    required
                    value={form.company_name}
                    onChange={(e) => setForm({ ...form, company_name: e.target.value })}
                    placeholder="Green Earth Recyclers Pvt Ltd"
                    className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Authorization / License No. *</label>
                  <input
                    type="text"
                    required
                    value={form.auth_number}
                    onChange={(e) => setForm({ ...form, auth_number: e.target.value })}
                    placeholder="KSPCB/WMC/2026/..."
                    className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Issuing Authority</label>
                  <select
                    value={form.issuing_authority}
                    onChange={(e) => setForm({ ...form, issuing_authority: e.target.value })}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm bg-white"
                  >
                    <option value="KSPCB">KSPCB</option>
                    <option value="CPCB">CPCB</option>
                    <option value="State PCB">State PCB</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">6-Digit PIN *</label>
                  <input
                    type="text"
                    required
                    minLength={6}
                    maxLength={6}
                    value={form.service_area_pin}
                    onChange={(e) => {
                      setForm({ ...form, service_area_pin: e.target.value });
                      applyLocalityPreset(e.target.value);
                    }}
                    className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Service Radius (km)</label>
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

              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Facility Address *</label>
                <input
                  type="text"
                  required
                  value={form.address}
                  onChange={(e) => setForm({ ...form, address: e.target.value })}
                  placeholder="Plot No, Industrial Area / Street"
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-600 mb-1 flex items-center gap-1">
                    <MapPin className="w-3.5 h-3.5 text-emerald-600" /> Latitude
                  </label>
                  <input
                    type="number"
                    step="0.0001"
                    value={form.latitude}
                    onChange={(e) => setForm({ ...form, latitude: e.target.value })}
                    className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-600 mb-1 flex items-center gap-1">
                    <MapPin className="w-3.5 h-3.5 text-emerald-600" /> Longitude
                  </label>
                  <input
                    type="number"
                    step="0.0001"
                    value={form.longitude}
                    onChange={(e) => setForm({ ...form, longitude: e.target.value })}
                    className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 mb-2">
                  Accepted E-Waste Categories *
                </label>
                <div className="flex flex-wrap gap-2">
                  {MODEL_CATEGORIES.map((cat) => {
                    const active = form.accepted_categories.includes(cat);
                    return (
                      <button
                        key={cat}
                        type="button"
                        onClick={() => toggleCategory(cat)}
                        className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition-colors ${
                          active
                            ? 'bg-emerald-600 text-white border-emerald-600'
                            : 'bg-slate-50 text-slate-700 border-slate-300 hover:bg-slate-100'
                        }`}
                      >
                        {CATEGORY_LABELS[cat]}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl bg-forest-900 hover:bg-forest-800 disabled:opacity-60 text-white font-semibold py-3 text-sm transition-colors mt-2"
          >
            {submitting
              ? 'Creating Account...'
              : roleType === 'organization'
              ? 'Register Organization'
              : 'Create Citizen Account'}
          </button>
        </form>

        <p className="text-sm text-slate-600 text-center mt-6">
          Already registered?{' '}
          <Link to="/login" className="font-semibold text-emerald-700 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
