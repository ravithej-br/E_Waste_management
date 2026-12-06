import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ArrowLeft, MapPin, Phone, XCircle } from 'lucide-react';
import { pickupsAPI } from '../../services/api';
import { CATEGORY_ICONS, formatCategoryLabel } from '../../utils/constants';
import { PickupStatusBadge, HazardBadge } from '../../components/StatusBadge';
import PickupTimeline from '../../components/PickupTimeline';
import { LoadingSpinner, ErrorAlert } from '../../components/LoadingState';

export default function PickupDetailPage() {
  const { id } = useParams();
  const [pickup, setPickup] = useState(null);
  const [photoUrl, setPhotoUrl] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [cancelling, setCancelling] = useState(false);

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

  const handleCancel = async () => {
    if (!window.confirm('Are you sure you want to cancel this pickup request?')) return;
    setCancelling(true);
    try {
      await pickupsAPI.cancel(id, { notes: 'Cancelled by user from tracking page.' });
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not cancel request.');
    } finally {
      setCancelling(false);
    }
  };

  if (loading) return <LoadingSpinner message="Loading pickup tracking details..." />;
  if (error) return <ErrorAlert message={error} onRetry={load} />;
  if (!pickup) return null;

  const st = (pickup.canonical_status || pickup.status || '').toUpperCase();
  const canCancel = ['PENDING', 'ACCEPTED', 'SCHEDULED'].includes(st);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <Link
          to="/user/pickups"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-600 hover:text-forest-900"
        >
          <ArrowLeft className="w-4 h-4" /> Back to My Pickups
        </Link>
        {canCancel && (
          <button
            type="button"
            disabled={cancelling}
            onClick={handleCancel}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl border border-rose-200 bg-rose-50 text-rose-700 hover:bg-rose-100 text-xs font-semibold"
          >
            <XCircle className="w-4 h-4" />
            {cancelling ? 'Cancelling...' : 'Cancel Request'}
          </button>
        )}
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
          <div className="flex items-center gap-3.5">
            <span className="text-4xl">{CATEGORY_ICONS[pickup.item_category] || '📦'}</span>
            <div>
              <p className="text-xs font-mono text-slate-500">{pickup.tracking_id}</p>
              <h1 className="text-xl font-extrabold text-slate-900">
                {formatCategoryLabel(pickup.item_category)} • {pickup.estimated_quantity}
              </h1>
              <div className="flex items-center gap-2 mt-1.5">
                <PickupStatusBadge status={st} />
                <HazardBadge level={pickup.hazard_level} />
              </div>
            </div>
          </div>

          <div className="text-sm text-slate-600 space-y-1">
            <p>
              Assigned Org:{' '}
              <strong className="text-slate-900">
                {pickup.vendor_company || pickup.preferred_organization_name || 'Awaiting Organization Acceptance'}
              </strong>
            </p>
            {pickup.scheduled_date && (
              <p>
                Scheduled Collection: <strong>{new Date(pickup.scheduled_date).toLocaleString()}</strong>
              </p>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="space-y-3 text-sm">
            <h2 className="font-bold text-slate-900">Pickup Details</h2>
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
            {pickup.approx_weight_kg != null && (
              <p className="text-slate-700">Approx Weight: {pickup.approx_weight_kg} kg</p>
            )}
            {pickup.preferred_date && (
              <p className="text-slate-700">
                Preferred Slot: {pickup.preferred_date} ({pickup.preferred_time || 'Flexible'})
              </p>
            )}
            {pickup.additional_instructions && (
              <p className="text-slate-600 bg-slate-50 rounded-xl p-3 text-xs">
                <strong>Instructions:</strong> {pickup.additional_instructions}
              </p>
            )}
            {pickup.rejection_reason && (
              <p className="text-rose-800 bg-rose-50 border border-rose-200 rounded-xl p-3 text-xs">
                <strong>Rejection Reason:</strong> {pickup.rejection_reason}
              </p>
            )}
          </div>

          {photoUrl && (
            <div>
              <h2 className="font-bold text-sm text-slate-900 mb-2">Attached Waste Photo</h2>
              <img
                src={photoUrl}
                alt="Attached e-waste"
                className="w-full max-h-56 object-cover rounded-xl border border-slate-200"
              />
            </div>
          )}
        </div>

        <div className="pt-4 border-t border-slate-100">
          <PickupTimeline status={st} events={pickup.events || []} />
        </div>
      </div>
    </div>
  );
}
