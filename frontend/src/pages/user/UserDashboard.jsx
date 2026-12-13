import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Camera, CheckCircle2, Clock, MapPin } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { pickupsAPI } from '../../services/api';
import { CATEGORY_ICONS, formatCategoryLabel } from '../../utils/constants';
import { PickupStatusBadge } from '../../components/StatusBadge';
import { LoadingSpinner, ErrorAlert, EmptyState } from '../../components/LoadingState';

export default function UserDashboard() {
  const { user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [pickups, setPickups] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [summaryResponse, pickupsResponse] = await Promise.all([
        pickupsAPI.mySummary(),
        pickupsAPI.my(),
      ]);
      setSummary(summaryResponse.data);
      setPickups(pickupsResponse.data || []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load user dashboard.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  if (loading) return <LoadingSpinner message="Loading your dashboard..." />;

  return (
    <div className="space-y-6">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-slate-950">
            Welcome back, {user?.full_name?.split(' ')[0] || 'there'}
          </h1>
          <p className="mt-1 text-sm text-slate-600">Your next step towards a cleaner, greener tomorrow.</p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link to="/user/scanner" className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-forest-800">
            <Camera className="h-4 w-4" /> Scan E-Waste
          </Link>
          <Link to="/user/recyclers" className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:border-emerald-400 hover:text-forest-900">
            <MapPin className="h-4 w-4" /> Find Recyclers
          </Link>
        </div>
      </header>

      {error && <ErrorAlert message={error} onRetry={loadData} />}

      <section aria-label="Pickup summary" className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
            <span>Active Collections</span><Clock className="h-4 w-4 text-amber-600" />
          </div>
          <p className="mt-2 text-3xl font-bold text-slate-950">{summary?.pending_requests ?? 0}</p>
          <p className="mt-1 text-xs text-slate-500">Requests currently in progress</p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
            <span>Completed Collections</span><CheckCircle2 className="h-4 w-4 text-emerald-700" />
          </div>
          <p className="mt-2 text-3xl font-bold text-slate-950">{summary?.completed_pickups ?? 0}</p>
          <p className="mt-1 text-xs text-slate-500">Items responsibly processed</p>
        </div>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center justify-between gap-3">
          <h2 className="font-bold text-slate-950">Recent collection activity</h2>
          <Link to="/user/pickups" className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-800 hover:underline">
            View all <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        {pickups.length === 0 ? (
          <EmptyState
            title="No pickup requests yet"
            description="Scan an e-waste item to get started with a collection request."
            action={
              <Link to="/user/scanner" className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-4 py-2 text-sm font-semibold text-white hover:bg-forest-800">
                Scan E-Waste <ArrowRight className="h-4 w-4" />
              </Link>
            }
          />
        ) : (
          <div className="divide-y divide-slate-100">
            {pickups.slice(0, 5).map((pickup) => (
              <Link
                key={pickup.id}
                to={`/user/pickups/${pickup.id}`}
                className="flex items-center justify-between gap-3 rounded-xl px-2 py-3 transition hover:bg-slate-50"
              >
                <div className="flex min-w-0 items-center gap-3">
                  <span className="text-xl" aria-hidden="true">{CATEGORY_ICONS[pickup.item_category] || '📦'}</span>
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-slate-900">
                      {formatCategoryLabel(pickup.item_category)} · {pickup.estimated_quantity}
                    </p>
                    <p className="truncate text-xs text-slate-500">
                      {pickup.tracking_id} · {pickup.locality}
                    </p>
                  </div>
                </div>
                <PickupStatusBadge status={pickup.canonical_status || pickup.status} />
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
