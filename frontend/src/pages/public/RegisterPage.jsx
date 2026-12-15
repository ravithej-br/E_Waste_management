import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { AlertCircle, ArrowLeft, ArrowRight, Building2, CheckCircle2, Eye, EyeOff, MapPin, UserRound } from 'lucide-react';
import { useAuth, getDashboardPathForRole } from '../../context/AuthContext';
import { BENGALURU_LOCALITIES, CATEGORY_LABELS } from '../../utils/constants';
import OrganizationLocationPicker from '../../components/OrganizationLocationPicker';

const MODEL_CATEGORIES = Object.keys(CATEGORY_LABELS);
const ORGANIZATION_STEPS = ['Basic information', 'Contact & address', 'License & categories', 'Review'];
const INPUT_CLASS = 'w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm outline-none transition focus:border-emerald-600 focus:ring-2 focus:ring-emerald-100';

function Field({ label, children, className = '' }) {
  return (
    <label className={`block ${className}`}>
      <span className="mb-1.5 block text-sm font-medium text-slate-700">{label}</span>
      {children}
    </label>
  );
}

export default function RegisterPage() {
  const [searchParams] = useSearchParams();
  const [roleType, setRoleType] = useState(searchParams.get('role') === 'organization' ? 'organization' : 'user');
  const [step, setStep] = useState(0);
  const { register } = useAuth();
  const navigate = useNavigate();
  const [registeredOrganization, setRegisteredOrganization] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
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

  const updateForm = (event) => {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  };

  const toggleCategory = (category) => {
    setForm((current) => ({
      ...current,
      accepted_categories: current.accepted_categories.includes(category)
        ? current.accepted_categories.filter((item) => item !== category)
        : [...current.accepted_categories, category],
    }));
  };

  const applyLocalityPreset = (pin) => {
    const locality = BENGALURU_LOCALITIES.find((item) => item.pin === pin);
    if (locality) {
      setForm((current) => ({
        ...current,
        service_area_pin: locality.pin,
        latitude: locality.lat,
        longitude: locality.lon,
      }));
    }
  };

  const continueOrganization = (event) => {
    const currentForm = event.currentTarget.form;
    if (currentForm?.reportValidity()) {
      setStep((current) => Math.min(current + 1, ORGANIZATION_STEPS.length - 1));
      setError(null);
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (submitting) return;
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
      if (roleType === 'organization') {
        setRegisteredOrganization(true);
      } else {
        navigate(getDashboardPathForRole(profile.role), { replace: true });
      }
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(Array.isArray(detail) ? detail.map((item) => item.msg).join(', ') : detail || 'Registration failed.');
    } finally {
      setSubmitting(false);
    }
  };

  if (registeredOrganization) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 sm:px-6">
        <div className="rounded-3xl border border-emerald-200 bg-white p-8 text-center shadow-sm">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-emerald-50 text-emerald-800">
            <CheckCircle2 className="h-6 w-6" />
          </div>
          <h1 className="mt-4 text-2xl font-bold text-slate-950">Application submitted</h1>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            Your organization account is pending verification. You can review its status in your dashboard while an administrator reviews the application.
          </p>
          <button
            type="button"
            onClick={() => navigate(getDashboardPathForRole('organization'), { replace: true })}
            className="mt-6 inline-flex items-center gap-2 rounded-xl bg-forest-900 px-5 py-3 text-sm font-semibold text-white hover:bg-forest-800"
          >
            View verification status <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <header className="mb-6">
          <h1 className="text-2xl font-bold tracking-tight text-slate-950">Create your EcoScan account</h1>
          <p className="mt-1 text-sm text-slate-600">Choose an account type to get started.</p>
        </header>

        <div className="mb-6 grid grid-cols-2 gap-2 rounded-2xl bg-slate-100 p-1.5">
          {[
            { role: 'user', label: 'Citizen', icon: UserRound },
            { role: 'organization', label: 'Recycling organization', icon: Building2 },
          ].map(({ role, label, icon: Icon }) => (
            <button
              key={role}
              type="button"
              onClick={() => {
                setRoleType(role);
                setStep(0);
                setError(null);
              }}
              className={`flex items-center justify-center gap-2 rounded-xl py-2.5 text-sm font-semibold transition ${
                roleType === role ? 'bg-white text-forest-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Icon className="h-4 w-4" /> {label}
            </button>
          ))}
        </div>

        {roleType === 'organization' && (
          <div className="mb-6">
            <div className="mb-2 flex items-center justify-between gap-2">
              <p className="text-sm font-semibold text-slate-800">{ORGANIZATION_STEPS[step]}</p>
              <p className="text-xs text-slate-500">Step {step + 1} of {ORGANIZATION_STEPS.length}</p>
            </div>
            <div className="grid grid-cols-4 gap-1.5" aria-label="Organization registration progress">
              {ORGANIZATION_STEPS.map((label, index) => (
                <div key={label} className={`h-1.5 rounded-full ${index <= step ? 'bg-emerald-600' : 'bg-slate-200'}`} />
              ))}
            </div>
          </div>
        )}

        {error && (
          <div role="alert" className="mb-5 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-800">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-5">
          {(roleType === 'user' || step === 0) && (
            <div className="space-y-4">
              {roleType === 'organization' && (
                <Field label="Organization name">
                  <input name="company_name" required value={form.company_name} onChange={updateForm} placeholder="Organization legal name" className={INPUT_CLASS} />
                </Field>
              )}
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label={roleType === 'organization' ? 'Contact person' : 'Full name'}>
                  <input name="full_name" required value={form.full_name} onChange={updateForm} autoComplete="name" className={INPUT_CLASS} />
                </Field>
                <Field label="Username">
                  <input name="username" required minLength={3} value={form.username} onChange={updateForm} autoComplete="username" className={INPUT_CLASS} />
                </Field>
                <Field label="Email">
                  <input name="email" type="email" required value={form.email} onChange={updateForm} autoComplete="email" className={INPUT_CLASS} />
                </Field>
                <Field label="Password (minimum 6 characters)">
                  <div className="relative">
                    <input
                      name="password"
                      type={showPassword ? 'text' : 'password'}
                      required
                      minLength={6}
                      value={form.password}
                      onChange={updateForm}
                      autoComplete="new-password"
                      className={`${INPUT_CLASS} pr-12`}
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword((visible) => !visible)}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-lg p-1.5 text-slate-500 transition hover:bg-slate-100 hover:text-slate-700"
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                      aria-pressed={showPassword}
                    >
                      {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                </Field>
              </div>
            </div>
          )}

          {(roleType === 'user' || step === 1) && (
            <div className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="Phone number">
                  <input name="phone" type="tel" value={form.phone} onChange={updateForm} autoComplete="tel" placeholder="+91 98765 43210" className={INPUT_CLASS} />
                </Field>
                <Field label="City">
                  <input name="city" required value={form.city} onChange={updateForm} autoComplete="address-level2" className={INPUT_CLASS} />
                </Field>
              </div>
              <Field label={roleType === 'organization' ? 'Facility address' : 'Address'}>
                <input name="address" required={roleType === 'organization'} value={form.address} onChange={updateForm} autoComplete="street-address" className={INPUT_CLASS} />
              </Field>
              {roleType === 'user' ? (
                <Field label="Postal code">
                  <input name="pin_code" value={form.pin_code} onChange={updateForm} autoComplete="postal-code" className={INPUT_CLASS} />
                </Field>
              ) : (
                <>
                  <div className="grid gap-4 sm:grid-cols-2">
                    <Field label="Service area PIN">
                      <input
                        name="service_area_pin"
                        type="text"
                        required
                        minLength={6}
                        maxLength={6}
                        value={form.service_area_pin}
                        onChange={(event) => {
                          updateForm(event);
                          applyLocalityPreset(event.target.value);
                        }}
                        className={INPUT_CLASS}
                      />
                    </Field>
                    <Field label="Service radius (km)">
                      <input name="service_radius_km" type="number" min={1} max={100} required value={form.service_radius_km} onChange={updateForm} className={INPUT_CLASS} />
                    </Field>
                  </div>
                  <OrganizationLocationPicker
                    latitude={Number(form.latitude)}
                    longitude={Number(form.longitude)}
                    address={form.address}
                    onChange={({ latitude, longitude, address }) => {
                      setForm((current) => ({
                        ...current,
                        latitude,
                        longitude,
                        ...(address ? { address } : {}),
                      }));
                    }}
                  />
                  <p className="flex items-start gap-2 text-xs leading-5 text-slate-500">
                    <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
                    Search for your facility or click the map to select its exact location. Coordinates are saved automatically.
                  </p>
                </>
              )}
            </div>
          )}

          {roleType === 'organization' && step === 2 && (
            <div className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="Authorization / license number">
                  <input name="auth_number" required value={form.auth_number} onChange={updateForm} className={INPUT_CLASS} />
                </Field>
                <Field label="Issuing authority">
                  <select name="issuing_authority" required value={form.issuing_authority} onChange={updateForm} className={INPUT_CLASS}>
                    <option value="KSPCB">KSPCB</option>
                    <option value="CPCB">CPCB</option>
                    <option value="State PCB">State PCB</option>
                  </select>
                </Field>
              </div>
              <Field label="Website (optional)">
                <input name="website" type="url" value={form.website} onChange={updateForm} className={INPUT_CLASS} />
              </Field>
              <Field label="Accepted e-waste categories">
                <div className="flex flex-wrap gap-2">
                  {MODEL_CATEGORIES.map((category) => {
                    const selected = form.accepted_categories.includes(category);
                    return (
                      <button
                        key={category}
                        type="button"
                        aria-pressed={selected}
                        onClick={() => toggleCategory(category)}
                        className={`rounded-xl border px-3 py-2 text-xs font-semibold transition ${
                          selected
                            ? 'border-emerald-700 bg-emerald-700 text-white'
                            : 'border-slate-300 bg-white text-slate-700 hover:border-emerald-400'
                        }`}
                      >
                        {CATEGORY_LABELS[category]}
                      </button>
                    );
                  })}
                </div>
              </Field>
              <Field label="Organization description (optional)">
                <textarea name="description" rows={3} value={form.description} onChange={updateForm} className={INPUT_CLASS} />
              </Field>
            </div>
          )}

          {roleType === 'organization' && step === 3 && (
            <div className="space-y-4 rounded-2xl border border-slate-200 bg-slate-50 p-5">
              <h2 className="font-semibold text-slate-900">Review your application</h2>
              <dl className="grid gap-3 text-sm sm:grid-cols-2">
                {[
                  ['Organization', form.company_name],
                  ['Contact person', form.full_name],
                  ['Email', form.email],
                  ['Phone', form.phone || 'Not provided'],
                  ['Address', [form.address, form.city, form.service_area_pin].filter(Boolean).join(', ')],
                  ['License', `${form.issuing_authority}: ${form.auth_number}`],
                  ['Service radius', `${form.service_radius_km} km`],
                  ['Accepted categories', form.accepted_categories.map((category) => CATEGORY_LABELS[category]).join(', ')],
                ].map(([label, value]) => (
                  <div key={label}>
                    <dt className="text-xs font-medium text-slate-500">{label}</dt>
                    <dd className="mt-0.5 break-words font-medium text-slate-900">{value || '—'}</dd>
                  </div>
                ))}
              </dl>
              <p className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs leading-5 text-amber-900">
                After submission, your organization will remain pending until an administrator verifies the application.
              </p>
            </div>
          )}

          {roleType === 'user' ? (
            <button type="submit" disabled={submitting} className="w-full rounded-xl bg-forest-900 py-3 text-sm font-semibold text-white transition hover:bg-forest-800 disabled:cursor-not-allowed disabled:opacity-60">
              {submitting ? 'Creating account…' : 'Create citizen account'}
            </button>
          ) : (
            <div className="flex items-center justify-between gap-3">
              {step > 0 ? (
                <button type="button" onClick={() => setStep((current) => current - 1)} className="inline-flex items-center gap-2 rounded-xl border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">
                  <ArrowLeft className="h-4 w-4" /> Back
                </button>
              ) : <span />}
              {step < ORGANIZATION_STEPS.length - 1 ? (
                <button type="button" onClick={continueOrganization} className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-forest-800">
                  Continue <ArrowRight className="h-4 w-4" />
                </button>
              ) : (
                <button type="submit" disabled={submitting} className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-forest-800 disabled:cursor-not-allowed disabled:opacity-60">
                  {submitting ? 'Submitting…' : 'Submit application'} <ArrowRight className="h-4 w-4" />
                </button>
              )}
            </div>
          )}
        </form>

        <p className="mt-6 text-center text-sm text-slate-600">
          Already registered? <Link to="/login" className="font-semibold text-emerald-800 hover:underline">Sign in</Link>
        </p>
      </section>
    </div>
  );
}
