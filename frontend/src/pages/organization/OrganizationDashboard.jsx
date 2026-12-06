import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import {
  Inbox,
  CheckCircle2,
  Clock,
  Scale,
  AlertTriangle,
  ArrowRight,
} from 'lucide-react';
import { organizationsAPI } from '../../services/api';
import { formatCategoryLabel } from '../../utils/constants';
import { VerificationBadge } from '../../components/StatusBadge';
import { LoadingSpinner, ErrorAlert } from '../../components/LoadingState';

const PIE_COLORS = ['#059669', '#0d9488', '#0284c7', '#d97706', '#dc2626', '#6366f1', '#64748b'];

export default function OrganizationDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await organizationsAPI.me();
      setData(res.data);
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

  const org = data?.organization || {};
  const stats = data?.stats || {};
  const monthly = data?.monthly_stats || [];
  const categories = (data?.category_breakdown || []).map((c) => ({
    ...c,
    name: formatCategoryLabel(c.category),
  }));
  const isApproved = org.approval_status === 'approved';

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5 flex-wrap">
            <h1 className="text-2xl font-extrabold text-slate-900">{org.company_name}</h1>
            <VerificationBadge status={org.approval_status} isDemoSample={org.is_demo_sample} />
          </div>
          <p className="text-sm text-slate-600 mt-0.5">
            {org.issuing_authority}: {org.auth_number} • {org.address || org.city}
          </p>
        </div>
        {isApproved && (
          <Link
            to="/organization/requests"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold shadow-sm shrink-0"
          >
            Manage Requests <ArrowRight className="w-4 h-4" />
          </Link>
        )}
      </div>

      {!isApproved && (
        <div className="rounded-2xl bg-amber-50 border border-amber-200 p-5 flex items-start gap-3">
          <AlertTriangle className="w-6 h-6 text-amber-600 shrink-0 mt-0.5" />
          <div className="text-sm text-amber-900">
            <p className="font-bold">
              Organization Status: {org.approval_status?.toUpperCase()}
            </p>
            <p className="mt-1">
              {org.approval_status === 'pending'
                ? 'Your organization profile is awaiting Administrator verification. Once approved, you can view and accept incoming pickup requests.'
                : `Your organization cannot accept pickup requests (${org.rejection_reason || 'verification required'}).`}
            </p>
            <Link
              to="/organization/profile"
              className="inline-block mt-2 text-xs font-bold underline text-amber-950"
            >
              Review / Update Organization Profile
            </Link>
          </div>
        </div>
      )}

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-2xl bg-white border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
            <span>Incoming Requests</span>
            <Inbox className="w-4 h-4 text-emerald-600" />
          </div>
          <p className="text-3xl font-extrabold text-slate-900 mt-2">
            {(stats.pending_direct_requests || 0) + (stats.open_pool_available || 0)}
          </p>
          <p className="text-xs text-slate-500 mt-1">
            {stats.pending_direct_requests || 0} direct • {stats.open_pool_available || 0} open pool
          </p>
        </div>

        <div className="rounded-2xl bg-white border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
            <span>Active Pipeline</span>
            <Clock className="w-4 h-4 text-sky-600" />
          </div>
          <p className="text-3xl font-extrabold text-slate-900 mt-2">
            {(stats.accepted_requests || 0) + (stats.scheduled_requests || 0) + (stats.picked_up_requests || 0)}
          </p>
          <p className="text-xs text-slate-500 mt-1">
            {stats.scheduled_requests || 0} scheduled • {stats.picked_up_requests || 0} picked up
          </p>
        </div>

        <div className="rounded-2xl bg-white border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
            <span>Completed Recycled</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          </div>
          <p className="text-3xl font-extrabold text-slate-900 mt-2">{stats.completed_collections ?? 0}</p>
          <p className="text-xs text-slate-500 mt-1">{stats.total_units_collected ?? 0} total units collected</p>
        </div>

        <div className="rounded-2xl bg-emerald-50 border border-emerald-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-emerald-800">
            <span>Est. Collected Weight</span>
            <Scale className="w-4 h-4 text-emerald-700" />
          </div>
          <p className="text-3xl font-extrabold text-forest-900 mt-2">
            {stats.estimated_total_weight_kg ?? 0} kg
          </p>
          <p className="text-[11px] text-emerald-800 mt-1">Based on picked-up & recycled logs</p>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <h2 className="font-bold text-slate-900 mb-1">Monthly Collection Volume</h2>
          <p className="text-xs text-slate-500 mb-4">Collections and estimated weight (kg) from database records</p>
          {monthly.length === 0 ? (
            <p className="text-sm text-slate-500 py-16 text-center">
              No completed collections recorded yet.
            </p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={monthly}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="collections" name="Collections" fill="#059669" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="weight_kg" name="Est. Weight (kg)" fill="#0f4d3a" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <h2 className="font-bold text-slate-900 mb-1">Waste Category Breakdown</h2>
          <p className="text-xs text-slate-500 mb-4">Distribution across handled collections</p>
          {categories.length === 0 ? (
            <p className="text-sm text-slate-500 py-16 text-center">No category statistics yet.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={categories}
                    dataKey="count"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={80}
                    label={({ name, percent }) => `${name} (${Math.round(percent * 100)}%)`}
                  >
                    {categories.map((entry, idx) => (
                      <Cell key={entry.category} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
