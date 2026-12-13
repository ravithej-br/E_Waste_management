import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, ArrowRight, CalendarClock, CheckCircle2, Clock, Inbox } from 'lucide-react';
import { organizationsAPI } from '../../services/api';
import { VerificationBadge } from '../../components/StatusBadge';
import { LoadingSpinner, ErrorAlert } from '../../components/LoadingState';

export default function OrganizationDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await organizationsAPI.me();
      setData(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load organization dashboard.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingSpinner message="Loading organization dashboard..." />;
  if (error) return <ErrorAlert message={error} onRetry={load} />;

  const organization = data?.organization || {};
  const stats = data?.stats || {};
  const approved = organization.approval_status === 'approved';
  const activeRequests =
    (stats.accepted_requests || 0) +
    (stats.scheduled_requests || 0) +
    (stats.picked_up_requests || 0);

  const cards = [
    { title: 'New collection requests', value: (stats.pending_direct_requests || 0) + (stats.open_pool_available || 0), icon: Inbox },
    { title: 'Accepted collections', value: stats.accepted_requests || 0, icon: CheckCircle2 },
    { title: 'Scheduled pickups', value: stats.scheduled_requests || 0, icon: CalendarClock },
    { title: 'Completed pickups', value: stats.completed_collections || 0, icon: Clock },
  ];

  return (
    <div className="space-y-6">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold text-slate-950">{organization.company_name || 'Recycler Dashboard'}</h1>
            <VerificationBadge status={organization.approval_status} isDemoSample={organization.is_demo_sample} />
          </div>
          <p className="mt-1 text-sm text-slate-600">{organization.address || organization.city}</p>
        </div>
        {approved && (
          <Link to="/organization/requests" className="inline-flex items-center gap-2 self-start rounded-xl bg-forest-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-forest-800">
            Review requests <ArrowRight className="h-4 w-4" />
          </Link>
        )}
      </header>

      {!approved && (
        <section className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-5">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
          <div className="text-sm text-amber-950">
            <h2 className="font-semibold">Verification {organization.approval_status || 'required'}</h2>
            <p className="mt-1 text-amber-900">
              {organization.approval_status === 'pending'
                ? 'Your application is awaiting review. Pickup requests will be available after approval.'
                : `Your organization cannot accept pickup requests${organization.rejection_reason ? `: ${organization.rejection_reason}` : '.'}`}
            </p>
            <Link to="/organization/profile" className="mt-2 inline-flex text-xs font-semibold underline">
              Review organization profile
            </Link>
          </div>
        </section>
      )}

      <section aria-label="Recycler performance" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map(({ title, value, icon: Icon }) => (
          <article key={title} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
              <span>{title}</span><Icon className="h-4 w-4 text-emerald-700" />
            </div>
            <p className="mt-2 text-3xl font-bold text-slate-950">{value}</p>
          </article>
        ))}
      </section>

      {approved && (
        <Link
          to="/organization/schedule"
          className="flex items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 transition hover:border-emerald-300 hover:shadow-sm"
        >
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-800">
              <CalendarClock className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-slate-900">Collection schedule</h2>
              <p className="mt-0.5 text-xs text-slate-500">{activeRequests} active requests in your collection pipeline</p>
            </div>
          </div>
          <ArrowRight className="h-4 w-4 shrink-0 text-slate-400" />
        </Link>
      )}
    </div>
  );
}
