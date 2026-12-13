import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { ArrowLeft, ArrowRight, CheckCircle2, LocateFixed, Send, Upload } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { pickupsAPI, organizationsAPI, categoriesAPI } from '../../services/api';
import { CATEGORY_LABELS, TIME_SLOTS, formatCategoryLabel } from '../../utils/constants';
import { useGeolocation } from '../../hooks/useGeolocation';
import LeafletMap from '../../components/LeafletMap';
import { ErrorAlert } from '../../components/LoadingState';

const STEPS = ['Item details', 'Collection details', 'Review'];
const INPUT_CLASS = 'w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm outline-none transition focus:border-emerald-600 focus:ring-2 focus:ring-emerald-100';

function Field({ label, children }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-medium text-slate-700">{label}</span>
      {children}
    </label>
  );
}

export default function CreatePickupPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const { user } = useAuth();
  const routeState = location.state || {};
  const { coords, locating, requestLocation, setManualLocation } = useGeolocation();
  const [step, setStep] = useState(0);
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
    categoriesAPI.list()
      .then(({ data }) => {
        if (Array.isArray(data) && data.length > 0) setCategories(data.map((category) => category.slug));
      })
      .catch((err) => setError(err.response?.data?.detail || 'Could not load the waste categories.'));
  }, []);

  useEffect(() => {
    organizationsAPI.nearby({ lat: form.latitude, lon: form.longitude, limit: 30 })
      .then(({ data }) => setOrgs(data.organizations || []))
      .catch((err) => setError(err.response?.data?.detail || 'Could not load nearby organizations.'));
  }, [form.latitude, form.longitude]);

  useEffect(() => {
    if (!coords.isDefault) {
      setForm((current) => ({ ...current, latitude: coords.lat, longitude: coords.lon }));
    }
  }, [coords]);

  const updateForm = (event) => {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  };

  const advanceStep = (event) => {
    if (event.currentTarget.form?.reportValidity()) {
      setStep((current) => Math.min(current + 1, STEPS.length - 1));
      setError(null);
    }
  };

  const handlePhotoUpload = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setUploadingPhoto(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const { data } = await pickupsAPI.uploadPhoto(formData);
      setForm((current) => ({ ...current, photo_filename: data.photo_filename, photo_consent: true }));
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to upload waste photo.');
    } finally {
      setUploadingPhoto(false);
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (submitting) return;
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
      setError(Array.isArray(detail) ? detail.map((item) => item.msg).join(', ') : detail || 'Failed to submit pickup request.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <header>
        <h1 className="text-2xl font-bold text-slate-950">Request a pickup</h1>
        <p className="mt-1 text-sm text-slate-600">Share a few details to arrange responsible collection.</p>
      </header>

      <section aria-label="Pickup request progress" className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-5">
        <div className="mb-3 flex items-center justify-between gap-2">
          {STEPS.map((title, index) => (
            <span key={title} className={`text-xs font-semibold ${index === step ? 'text-emerald-800' : 'text-slate-500'}`}>
              <span className="mr-1.5">{index + 1}.</span>{title}
            </span>
          ))}
        </div>
        <div className="grid grid-cols-3 gap-1.5">
          {STEPS.map((title, index) => (
            <div key={title} className={`h-1.5 rounded-full ${index <= step ? 'bg-emerald-600' : 'bg-slate-200'}`} />
          ))}
        </div>
      </section>

      {error && <ErrorAlert message={error} />}

      <form onSubmit={handleSubmit} className="space-y-5">
        {step === 0 && (
          <section className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="E-waste category">
                <select name="item_category" value={form.item_category} onChange={updateForm} className={INPUT_CLASS}>
                  {categories.map((category) => <option key={category} value={category}>{formatCategoryLabel(category)}</option>)}
                </select>
              </Field>
              <Field label="Preferred recycler (optional · gets first offer)">
                <select name="preferred_organization_id" value={form.preferred_organization_id} onChange={updateForm} className={INPUT_CLASS}>
                  <option value="">Let EcoScan find the nearest recycler automatically</option>
                  {orgs.map((organization) => (
                    <option key={organization.id} value={organization.id}>{organization.company_name} · {organization.distance_km} km</option>
                  ))}
                </select>
              </Field>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <Field label="Number of items">
                <input name="quantity_count" type="number" min={1} required value={form.quantity_count} onChange={updateForm} className={INPUT_CLASS} />
              </Field>
              <Field label="Quantity description">
                <input name="estimated_quantity" required value={form.estimated_quantity} onChange={updateForm} placeholder="e.g. 2 laptop batteries" className={INPUT_CLASS} />
              </Field>
              <Field label="Approximate weight (kg, optional)">
                <input name="approx_weight_kg" type="number" min="0.1" step="0.1" value={form.approx_weight_kg} onChange={updateForm} className={INPUT_CLASS} />
              </Field>
            </div>

            <Field label="Waste photo (optional)">
              <div className="flex flex-wrap items-center gap-3">
                <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-slate-300 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50">
                  <Upload className="h-4 w-4 text-emerald-700" />
                  {uploadingPhoto ? 'Uploading…' : form.photo_filename ? 'Replace photo' : 'Attach photo'}
                  <input type="file" accept=".jpg,.jpeg,.png,.webp" onChange={handlePhotoUpload} disabled={uploadingPhoto} className="sr-only" />
                </label>
                {form.photo_filename && (
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-800">
                    <CheckCircle2 className="h-4 w-4" /> Photo attached
                  </span>
                )}
              </div>
            </Field>
          </section>
        )}

        {step === 1 && (
          <section className="space-y-5">
            <div className="grid gap-5 lg:grid-cols-2">
              <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="Locality or area">
                    <input name="locality" required value={form.locality} onChange={updateForm} className={INPUT_CLASS} />
                  </Field>
                  <Field label="6-digit PIN code">
                    <input name="pin_code" required minLength={6} maxLength={6} value={form.pin_code} onChange={updateForm} className={INPUT_CLASS} />
                  </Field>
                </div>
                <Field label="Pickup address (private until accepted)">
                  <textarea name="address_line" rows={2} minLength={5} required value={form.address_line} onChange={updateForm} placeholder="House or flat, street, landmark" className={INPUT_CLASS} />
                </Field>
                <Field label="Contact phone">
                  <input name="contact_phone" type="tel" minLength={7} required value={form.contact_phone} onChange={updateForm} className={INPUT_CLASS} />
                </Field>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field label="Preferred date">
                    <input name="preferred_date" type="date" required min={tomorrow} value={form.preferred_date} onChange={updateForm} className={INPUT_CLASS} />
                  </Field>
                  <Field label="Preferred time">
                    <select name="preferred_time" value={form.preferred_time} onChange={updateForm} className={INPUT_CLASS}>
                      {TIME_SLOTS.map((slot) => <option key={slot} value={slot}>{slot}</option>)}
                    </select>
                  </Field>
                </div>
                <details className="rounded-xl border border-slate-200 px-3.5 py-3">
                  <summary className="cursor-pointer text-sm font-semibold text-slate-700">Add collection instructions</summary>
                  <textarea
                    name="additional_instructions"
                    rows={2}
                    value={form.additional_instructions}
                    onChange={updateForm}
                    placeholder="Gate, access, or item handling notes"
                    className={`${INPUT_CLASS} mt-3`}
                  />
                </details>
              </div>

              <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <h2 className="text-sm font-semibold text-slate-900">Pickup location</h2>
                    <p className="mt-1 text-xs text-slate-500">Move the pin or use your current location.</p>
                  </div>
                  <button type="button" onClick={requestLocation} disabled={locating} className="inline-flex shrink-0 items-center gap-1.5 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-900 disabled:opacity-60">
                    <LocateFixed className="h-3.5 w-3.5" /> {locating ? 'Locating…' : 'Use GPS'}
                  </button>
                </div>
                <LeafletMap
                  center={[Number(form.latitude), Number(form.longitude)]}
                  zoom={13}
                  userLocation={{ lat: Number(form.latitude), lon: Number(form.longitude), label: 'Pickup location' }}
                  organizations={orgs}
                  onMapClick={({ lat, lon }) => {
                    setManualLocation(lat, lon, 'Pinned Pickup Address');
                    setForm((current) => ({ ...current, latitude: lat, longitude: lon }));
                  }}
                  heightClass="h-64"
                />
                <div className="grid grid-cols-2 gap-3">
                  <Field label="Latitude">
                    <input name="latitude" type="number" step="0.0001" value={form.latitude} onChange={updateForm} className={INPUT_CLASS} />
                  </Field>
                  <Field label="Longitude">
                    <input name="longitude" type="number" step="0.0001" value={form.longitude} onChange={updateForm} className={INPUT_CLASS} />
                  </Field>
                </div>
              </div>
            </div>
            <p className="text-xs text-slate-500">Your full address and phone remain private until an authorized organization accepts your request.</p>
          </section>
        )}

        {step === 2 && (
          <section className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
            <h2 className="font-semibold text-slate-950">Review request</h2>
            <dl className="grid gap-4 text-sm sm:grid-cols-2">
              {[
                ['Category', formatCategoryLabel(form.item_category)],
                ['Items', `${form.quantity_count} · ${form.estimated_quantity}`],
                ['Preferred recycler', orgs.find((organization) => String(organization.id) === form.preferred_organization_id)?.company_name || 'Nearest verified recycler (automatic)'],
                ['Collection area', `${form.locality}, ${form.pin_code}`],
                ['Pickup address', form.address_line],
                ['Contact phone', form.contact_phone],
                ['Preferred time', `${form.preferred_date} · ${form.preferred_time}`],
                ['Waste photo', form.photo_filename ? 'Attached' : 'Not attached'],
              ].map(([label, value]) => (
                <div key={label}>
                  <dt className="text-xs font-medium text-slate-500">{label}</dt>
                  <dd className="mt-1 break-words font-medium text-slate-900">{value || '—'}</dd>
                </div>
              ))}
            </dl>
            <p className="rounded-xl bg-emerald-50 p-3 text-xs leading-5 text-emerald-900">
              The recycler will receive your location and collection details once the request is accepted.
            </p>
          </section>
        )}

        <div className="flex items-center justify-between gap-3">
          {step > 0 ? (
            <button type="button" onClick={() => setStep((current) => current - 1)} className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">
              <ArrowLeft className="h-4 w-4" /> Back
            </button>
          ) : <span />}
          {step < STEPS.length - 1 ? (
            <button type="button" onClick={advanceStep} className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-forest-800">
              Continue <ArrowRight className="h-4 w-4" />
            </button>
          ) : (
            <button type="submit" disabled={submitting || uploadingPhoto} className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-forest-800 disabled:cursor-not-allowed disabled:opacity-60">
              <Send className="h-4 w-4" /> {submitting ? 'Submitting…' : 'Submit pickup request'}
            </button>
          )}
        </div>
      </form>
    </div>
  );
}
