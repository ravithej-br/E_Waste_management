import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { PackagePlus, Eye, XCircle } from 'lucide-react';
import { pickupsAPI } from '../../services/api';
import { CATEGORY_ICONS, formatCategoryLabel } from '../../utils/constants';
import { PickupStatusBadge, HazardBadge } from '../../components/StatusBadge';
import { LoadingSpinner, ErrorAlert, EmptyState } from '../../components/LoadingState';

export default function MyPickupsPage() {
  const [pickups, setPickups] = useState([]);
  const [filter, setFilter] = useState('ALL');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [cancellingId, setCancellingId] = useState(null);

  const loadPickups = async () => {
    setLoading(true);
    setError(null);
    try {
      const { data } = await pickupsAPI.my();
      setPickups(data || []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load pickup requests.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPickups();
  }, []);

  const handleCancel = async (id) => {
    if (!window.confirm('Cancel this pending pickup request?')) return;
    setCancellingId(id);
    try {
      await pickupsAPI.cancel(id, { notes: 'Cancelled by citizen from My Pickups.' });
      await loadPickups();
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to cancel request.');
    } finally {
      setCancellingId(null);
    }
  };

  const filtered = pickups.filter((p) => {
    const st = (p.canonical_status || p.status || '').toUpperCase();
    if (filter === 'ALL') return true;
    if (filter === 'ACTIVE') return ['PENDING', 'ACCEPTED', 'SCHEDULED', 'PICKED_UP'].includes(st);
    return st === filter;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">My Pickup Requests</h1>
          <p className="text-sm text-slate-600">Track status updates, view audit timelines, or cancel eligible pending requests.</p>
        </div>
        <Link
          to="/user/pickups/new"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold shadow-sm"
        >
          <PackagePlus className="w-4 h-4" />
          New Pickup Request
        </Link>
      </div>

      <div className="flex flex-wrap gap-2">
        {['ALL', 'ACTIVE', 'PENDING', 'RECYCLED', 'CANCELLED', 'REJECTED'].map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setFilter(tab)}
            className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border transition-colors ${
              filter === tab
                ? 'bg-forest-900 text-white border-forest-900'
                : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
            }`}
          >
            {tab === 'ALL' ? 'All Requests' : tab.replace('_', ' ')}
          </button>
        ))}
      </div>

      {error && <ErrorAlert message={error} onRetry={loadPickups} />}

      {loading ? (
        <LoadingSpinner message="Loading your pickup requests..." />
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No pickup requests in this view"
          description="Create a pickup request after scanning your e-waste item or choosing a nearby verified organization."
        />
      ) : (
        <div className="space-y-3">
          {filtered.map((p) => {
            const st = (p.canonical_status || p.status || '').toUpperCase();
            const canCancel = ['PENDING', 'ACCEPTED', 'SCHEDULED'].includes(st);
            return (
              <div
                key={p.id}
                className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4"
              >
                <div className="flex items-start gap-3.5 min-w-0">
                  <span className="text-3xl">{CATEGORY_ICONS[p.item_category] || '📦'}</span>
                  <div className="space-y-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-bold text-slate-900 text-base">
                        {formatCategoryLabel(p.item_category)} — {p.estimated_quantity}
                      </span>
                      <PickupStatusBadge status={st} />
                      <HazardBadge level={p.hazard_level} />
                    </div>
                    <p className="text-xs text-slate-500 font-mono">
                      Tracking: {p.tracking_id} • Locality: {p.locality} ({p.pin_code})
                    </p>
                    <p className="text-xs text-slate-600">
                      Organization:{' '}
                      <strong>{p.vendor_company || p.preferred_organization_name || 'Open to Verified Recyclers'}</strong>
                      {p.preferred_date && ` • Preferred: ${p.preferred_date} ${p.preferred_time || ''}`}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <Link
                    to={`/user/pickups/${p.id}`}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-forest-900 hover:bg-forest-800 text-white text-xs font-semibold"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    Track Details
                  </Link>
                  {canCancel && (
                    <button
                      type="button"
                      disabled={cancellingId === p.id}
                      onClick={() => handleCancel(p.id)}
                      className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-rose-200 text-rose-700 hover:bg-rose-50 text-xs font-semibold"
                    >
                      <XCircle className="w-3.5 h-3.5" />
                      {cancellingId === p.id ? 'Cancelling...' : 'Cancel'}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
