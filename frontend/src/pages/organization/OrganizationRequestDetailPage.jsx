import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  ArrowLeft,
  Check,
  X,
  CalendarClock,
  Truck,
  Recycle,
  MapPin,
  Phone,
  Navigation,
} from 'lucide-react';
import { pickupsAPI } from '../../services/api';
import { CATEGORY_ICONS, formatCategoryLabel } from '../../utils/constants';
import { PickupStatusBadge, HazardBadge } from '../../components/StatusBadge';
import PickupTimeline from '../../components/PickupTimeline';
import LeafletMap from '../../components/LeafletMap';
import { LoadingSpinner, ErrorAlert } from '../../components/LoadingState';

export default function OrganizationRequestDetailPage() {
  const { id } = useParams();
  const [pickup, setPickup] = useState(null);
  const [photoUrl, setPhotoUrl] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const defaultSched = new Date(Date.now() + 86400000).toISOString().slice(0, 16);
  const [schedDateTime, setSchedDateTime] = useState(defaultSched);
  const [notes, setNotes] = useState('');

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const { data } = await pickupsAPI.getById(id);
      setPickup(data);
      if (data.photo_filename) {
        try {
          const blobRes = await pickupsAPI.getPhotoBlob(id);
          setPhotoUrl(URL.createObjectURL(blobRes.data));
        } catch {
          setPhotoUrl(null);
        }
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load pickup request.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  const runAction = async (fn) => {
    setBusy(true);
    setError(null);
    try {
      await fn();
      setNotes('');
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || 'Status update failed.');
    } finally {
      setBusy(false);
    }
  };

  const confirmAction = (message, action) => {
    if (window.confirm(message)) runAction(action);
  };

  if (loading) return <LoadingSpinner message="Loading request details..." />;
  if (error && !pickup) return <ErrorAlert message={error} onRetry={load} />;
  if (!pickup) return null;

  const st = (pickup.canonical_status || pickup.status || '').toUpperCase();
  const hasUnmaskedCoords = pickup.latitude != null && pickup.longitude != null && st !== 'PENDING';
  const directionsUrl = hasUnmaskedCoords
    ? `https://www.google.com/maps/dir/?api=1&destination=${pickup.latitude},${pickup.longitude}`
    : null;

  return (
    <div className="space-y-6">
      <Link
        to="/organization/requests"
        className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-600 hover:text-forest-900"
      >
        <ArrowLeft className="w-4 h-4" /> Back to Incoming & Active Requests
      </Link>

      {error && <ErrorAlert message={error} />}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
          <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-4">
            <div className="flex items-center gap-3.5">
              <span className="text-4xl">{CATEGORY_ICONS[pickup.item_category] || '📦'}</span>
              <div>
                <p className="text-xs font-mono text-slate-500">{pickup.tracking_id}</p>
                <h1 className="text-xl font-extrabold text-slate-900">
                  {formatCategoryLabel(pickup.item_category)} • {pickup.estimated_quantity}
                </h1>
                <div className="flex items-center gap-2 mt-1">
                  <PickupStatusBadge status={st} />
                  <HazardBadge level={pickup.hazard_level} />
                </div>
              </div>
            </div>
          </div>

          <div className="space-y-2.5 text-sm">
            <p className="text-slate-700">
              <strong>Citizen:</strong> {pickup.requester_name || 'Registered User'}
            </p>
            <p className="flex items-start gap-2 text-slate-700">
              <MapPin className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
              <span>
                {pickup.address_line} ({pickup.locality}, PIN {pickup.pin_code})
              </span>
            </p>
            <p className="flex items-center gap-2 text-slate-700">
              <Phone className="w-4 h-4 text-emerald-600" />
              <span>{pickup.contact_phone}</span>
            </p>
            {pickup.preferred_date && (
              <p className="text-slate-700">
                <strong>Citizen Preferred Window:</strong> {pickup.preferred_date} ({pickup.preferred_time || 'Flexible'})
              </p>
            )}
            {pickup.additional_instructions && (
              <p className="bg-slate-50 rounded-xl p-3 text-xs text-slate-700">
                <strong>Citizen Instructions:</strong> {pickup.additional_instructions}
              </p>
            )}
          </div>

          {photoUrl && (
            <div>
              <h3 className="text-xs font-semibold uppercase text-slate-500 mb-2">Citizen Submitted Waste Photo</h3>
              <img src={photoUrl} alt="Waste photo" className="w-full max-h-56 object-cover rounded-xl border" />
            </div>
          )}

          {/* Lifecycle Action Panel */}
          <div className="rounded-2xl bg-slate-50 border border-slate-200 p-4 space-y-3">
            <h3 className="text-sm font-bold text-slate-900">Collection Actions</h3>
            <input
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Optional collection or verification notes..."
              className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm"
            />

            {st === 'PENDING' && (
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => confirmAction('Accept this pickup request?', () => pickupsAPI.accept(id))}
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold"
                >
                  <Check className="w-4 h-4" /> Accept Request
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => confirmAction('Reject this pickup request?', () => pickupsAPI.reject(id, { rejection_reason: notes || 'Declined by organization' }))}
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-rose-200 bg-rose-50 text-rose-700 hover:bg-rose-100 text-xs font-semibold"
                >
                  <X className="w-4 h-4" /> Reject Request
                </button>
              </div>
            )}

            {(st === 'ACCEPTED' || st === 'SCHEDULED') && (
              <div className="space-y-3">
                <div className="flex flex-col sm:flex-row gap-2">
                  <input
                    type="datetime-local"
                    value={schedDateTime}
                    onChange={(e) => setSchedDateTime(e.target.value)}
                    className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      confirmAction('Schedule this collection for the selected time?', () =>
                        pickupsAPI.schedule(id, {
                          scheduled_date: new Date(schedDateTime).toISOString(),
                          notes: notes || 'Collection vehicle scheduled',
                        })
                      )
                    }
                    className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold"
                  >
                    <CalendarClock className="w-4 h-4" />
                    {st === 'SCHEDULED' ? 'Reschedule Slot' : 'Schedule Collection'}
                  </button>
                </div>

                <button
                  type="button"
                  disabled={busy}
                  onClick={() => confirmAction(
                    'Confirm that the waste has been collected?',
                    () => pickupsAPI.markPickedUp(id, { notes: notes || 'Waste collected from citizen doorstep' })
                  )}
                  className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold"
                >
                  <Truck className="w-4 h-4" /> Mark as Picked Up
                </button>
              </div>
            )}

            {st === 'PICKED_UP' && (
              <button
                type="button"
                disabled={busy}
                onClick={() => confirmAction(
                  'Confirm that this waste has been recycled and the collection is complete?',
                  () => pickupsAPI.complete(id, { notes: notes || 'Processed and recycled safely' })
                )}
                className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold"
              >
                <Recycle className="w-4 h-4" /> Mark as Recycled (Completed)
              </button>
            )}
          </div>

          <div className="pt-2 border-t border-slate-100">
            <PickupTimeline status={st} events={pickup.events || []} />
          </div>
        </div>

        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-sm text-slate-900">
              {hasUnmaskedCoords ? 'Exact Pickup Location' : 'Approximate Area (PIN Centroid)'}
            </h2>
            {directionsUrl && (
              <a
                href={directionsUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-700 hover:underline"
              >
                <Navigation className="w-3.5 h-3.5" /> Google Maps Directions
              </a>
            )}
          </div>
          {pickup.latitude != null && pickup.longitude != null && (
            <LeafletMap
              center={[pickup.latitude, pickup.longitude]}
              zoom={hasUnmaskedCoords ? 15 : 13}
              userLocation={{
                lat: pickup.latitude,
                lon: pickup.longitude,
                label: hasUnmaskedCoords ? pickup.address_line : pickup.locality,
              }}
              heightClass="h-80"
            />
          )}
        </div>
      </div>
    </div>
  );
}
