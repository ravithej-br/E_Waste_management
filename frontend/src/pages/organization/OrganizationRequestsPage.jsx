import React, { useEffect, useState, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { Check, X, Eye, MapPin, Phone, ShieldAlert } from 'lucide-react';
import { pickupsAPI } from '../../services/api';
import { CATEGORY_ICONS, formatCategoryLabel } from '../../utils/constants';
import { PickupStatusBadge, HazardBadge } from '../../components/StatusBadge';
import { LoadingSpinner, ErrorAlert, EmptyState } from '../../components/LoadingState';

function getPickupLoadError(error) {
  if (error.response) {
    const detail = error.response.data?.detail;
    return detail
      ? `Server error (${error.response.status}): ${detail}`
      : `Server returned HTTP ${error.response.status} while loading pickup requests.`;
  }
  if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') {
    return 'The pickup request timed out. Check the backend and retry.';
  }
  return 'Network error: could not reach the backend while loading pickup requests. Check your connection and retry.';
}

export default function OrganizationRequestsPage() {
  const [scope, setScope] = useState('incoming');
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [actionId, setActionId] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const { data } = await pickupsAPI.organizationPickups(scope);
      setRequests(data || []);
    } catch (err) {
      setError(getPickupLoadError(err));
    } finally {
      setLoading(false);
    }
  }, [scope]);

  useEffect(() => {
    load();
  }, [load]);

  const handleAccept = async (id) => {
    if (!window.confirm('Accept this pickup request?')) return;
    setActionId(id);
    setError(null);
    try {
      await pickupsAPI.accept(id);
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to accept pickup request.');
    } finally {
      setActionId(null);
    }
  };

  const handleReject = async (id) => {
    const reason = window.prompt('Enter rejection reason (sent to the user):', 'Schedule capacity full for requested slot.');
    if (reason === null) return;
    if (!window.confirm('Reject this pickup request?')) return;
    setActionId(id);
    setError(null);
    try {
      await pickupsAPI.reject(id, { rejection_reason: reason });
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to reject request.');
    } finally {
      setActionId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-950">Pickup requests</h1>
        <p className="text-sm text-slate-600">Review new requests and manage collections in progress.</p>
      </div>

      <div className="flex flex-wrap gap-2">
        {[
          { key: 'incoming', label: 'New' },
          { key: 'active', label: 'Active' },
          { key: 'history', label: 'Completed' },
        ].map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => setScope(tab.key)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold border transition-colors ${
              scope === tab.key
                ? 'bg-forest-900 text-white border-forest-900'
                : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {error && <ErrorAlert message={error} onRetry={load} />}

      {loading ? (
        <LoadingSpinner message="Loading pickup requests..." />
      ) : (scope === 'history'
        ? requests.filter((request) => ['COMPLETED', 'RECYCLED'].includes((request.canonical_status || request.status || '').toUpperCase()))
        : requests).length === 0 ? (
        <EmptyState
          title="No pickup requests in this queue"
          description="Pending requests targeted to your organization or matching your accepted e-waste streams will appear here."
        />
      ) : (
        <div className="space-y-3">
          {(scope === 'history'
            ? requests.filter((request) => ['COMPLETED', 'RECYCLED'].includes((request.canonical_status || request.status || '').toUpperCase()))
            : requests).map((r) => {
            const st = (r.canonical_status || r.status || '').toUpperCase();
            const isPending = st === 'PENDING';
            return (
              <div
                key={r.id}
                className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm flex flex-col lg:flex-row lg:items-center justify-between gap-4"
              >
                <div className="flex items-start gap-3.5 min-w-0">
                  <span className="text-3xl">{CATEGORY_ICONS[r.item_category] || '📦'}</span>
                  <div className="space-y-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-bold text-slate-900">
                        {formatCategoryLabel(r.item_category)} • {r.estimated_quantity}
                      </span>
                      <PickupStatusBadge status={st} />
                      <HazardBadge level={r.hazard_level} />
                      {r.preferred_organization_id && isPending && (
                        <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
                          Nearest-first offer
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-500 font-mono">
                      {r.tracking_id} • {r.locality} ({r.pin_code})
                      {r.distance_km != null && ` • ${r.distance_km} km away`}
                    </p>
                    <div className="flex flex-wrap gap-4 text-xs text-slate-600 pt-0.5">
                      <span className="inline-flex items-center gap-1">
                        <MapPin className="w-3.5 h-3.5 text-slate-400" /> {r.address_line}
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <Phone className="w-3.5 h-3.5 text-slate-400" /> {r.contact_phone}
                      </span>
                    </div>
                    {isPending && r.dispatch_expires_at && (
                      <p className="text-xs font-medium text-emerald-700">
                        First opportunity · respond by {new Date(r.dispatch_expires_at).toLocaleString()}
                      </p>
                    )}
                    {r.preferred_date && (
                      <p className="text-xs text-slate-500">
                        Preferred Slot: {r.preferred_date} ({r.preferred_time || 'Flexible'})
                      </p>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0 flex-wrap">
                  {isPending && (
                    <>
                      <button
                        type="button"
                        disabled={actionId === r.id}
                        onClick={() => handleAccept(r.id)}
                        className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold"
                      >
                        <Check className="w-3.5 h-3.5" />
                        Accept
                      </button>
                      {r.preferred_organization_id && (
                        <button
                          type="button"
                          disabled={actionId === r.id}
                          onClick={() => handleReject(r.id)}
                          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-rose-200 text-rose-700 hover:bg-rose-50 text-xs font-semibold"
                        >
                          <X className="w-3.5 h-3.5" />
                          Reject
                        </button>
                      )}
                    </>
                  )}
                  <Link
                    to={`/organization/requests/${r.id}`}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-forest-900 hover:bg-forest-800 text-white text-xs font-semibold"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    Manage / View
                  </Link>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
