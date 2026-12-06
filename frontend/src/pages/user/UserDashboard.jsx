import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Camera,
  MapPin,
  PackagePlus,
  ClipboardList,
  Clock,
  CheckCircle2,
  Leaf,
  ArrowRight,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { pickupsAPI, aiAPI } from '../../services/api';
import { CATEGORY_ICONS, formatCategoryLabel } from '../../utils/constants';
import { PickupStatusBadge } from '../../components/StatusBadge';
import { LoadingSpinner, ErrorAlert, EmptyState } from '../../components/LoadingState';

export default function UserDashboard() {
  const { user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [pickups, setPickups] = useState([]);
  const [scans, setScans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [sumRes, pickRes, scanRes] = await Promise.all([
        pickupsAPI.mySummary(),
        pickupsAPI.my(),
        aiAPI.myScans(),
      ]);
      setSummary(sumRes.data);
      setPickups(pickRes.data || []);
      setScans(scanRes.data || []);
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
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">
            Welcome back, {user?.full_name?.split(' ')[0] || 'Citizen'}
          </h1>
          <p className="text-sm text-slate-600">
            Identify e-waste with AI, review safe handling rules, and schedule doorstep pickups.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link
            to="/user/scanner"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold shadow-sm"
          >
            <Camera className="w-4 h-4" />
            AI Scan Item
          </Link>
          <Link
            to="/user/pickups/new"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-forest-900 hover:bg-forest-800 text-white text-sm font-semibold"
          >
            <PackagePlus className="w-4 h-4" />
            Request Pickup
          </Link>
        </div>
      </div>

      {error && <ErrorAlert message={error} onRetry={loadData} />}

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-2xl bg-white border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-xs font-semibold uppercase">
            <span>Total Requests</span>
            <ClipboardList className="w-4 h-4 text-emerald-600" />
          </div>
          <p className="text-3xl font-extrabold text-slate-900 mt-2">{summary?.total_requests ?? 0}</p>
          <p className="text-xs text-slate-500 mt-1">{summary?.total_ai_scans ?? 0} AI scans recorded</p>
        </div>

        <div className="rounded-2xl bg-white border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-xs font-semibold uppercase">
            <span>Active / Pending</span>
            <Clock className="w-4 h-4 text-amber-500" />
          </div>
          <p className="text-3xl font-extrabold text-slate-900 mt-2">{summary?.pending_requests ?? 0}</p>
          <p className="text-xs text-slate-500 mt-1">In collection pipeline</p>
        </div>

        <div className="rounded-2xl bg-white border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 text-xs font-semibold uppercase">
            <span>Completed Pickups</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
          </div>
          <p className="text-3xl font-extrabold text-slate-900 mt-2">{summary?.completed_pickups ?? 0}</p>
          <p className="text-xs text-slate-500 mt-1">{summary?.waste_quantity_submitted ?? 0} total items submitted</p>
        </div>

        <div className="rounded-2xl bg-emerald-50 border border-emerald-200 p-5 shadow-sm">
          <div className="flex items-center justify-between text-emerald-800 text-xs font-semibold uppercase">
            <span>Est. Impact (Recycled)</span>
            <Leaf className="w-4 h-4 text-emerald-700" />
          </div>
          <p className="text-3xl font-extrabold text-forest-900 mt-2">
            {summary?.estimated_recycled_weight_kg ?? 0} kg
          </p>
          <p className="text-[11px] text-emerald-800 mt-1">
            ~{summary?.estimated_co2_avoided_kg ?? 0} kg est. CO2e avoided
          </p>
        </div>
      </div>

      {/* Quick Navigation Strip */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Link
          to="/user/scanner"
          className="rounded-2xl bg-white border border-slate-200 hover:border-emerald-400 p-5 flex items-center justify-between transition-all"
        >
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center">
              <Camera className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-slate-900 text-sm">Scan E-Waste Photo</h3>
              <p className="text-xs text-slate-500">Camera or upload + AI classification</p>
            </div>
          </div>
          <ArrowRight className="w-4 h-4 text-slate-400" />
        </Link>

        <Link
          to="/user/recyclers"
          className="rounded-2xl bg-white border border-slate-200 hover:border-emerald-400 p-5 flex items-center justify-between transition-all"
        >
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center">
              <MapPin className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-slate-900 text-sm">Nearby Recyclers Map</h3>
              <p className="text-xs text-slate-500">Find verified facilities & directions</p>
            </div>
          </div>
          <ArrowRight className="w-4 h-4 text-slate-400" />
        </Link>

        <Link
          to="/user/pickups"
          className="rounded-2xl bg-white border border-slate-200 hover:border-emerald-400 p-5 flex items-center justify-between transition-all"
        >
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center">
              <ClipboardList className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-slate-900 text-sm">Track My Pickups</h3>
              <p className="text-xs text-slate-500">Timeline status & cancellation</p>
            </div>
          </div>
          <ArrowRight className="w-4 h-4 text-slate-400" />
        </Link>
      </div>

      {/* Recent Pickups & Recent AI Scans */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-bold text-slate-900">Recent Pickup Requests</h2>
            <Link to="/user/pickups" className="text-xs font-semibold text-emerald-700 hover:underline">
              View all
            </Link>
          </div>
          {pickups.length === 0 ? (
            <EmptyState
              title="No pickup requests yet"
              description="Scan an e-waste item or click Request Pickup to schedule doorstep collection."
            />
          ) : (
            <div className="divide-y divide-slate-100">
              {pickups.slice(0, 5).map((p) => (
                <Link
                  key={p.id}
                  to={`/user/pickups/${p.id}`}
                  className="py-3 flex items-center justify-between gap-3 hover:bg-slate-50 px-2 rounded-xl transition-colors"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <span className="text-2xl">{CATEGORY_ICONS[p.item_category] || '📦'}</span>
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-slate-900 truncate">
                        {formatCategoryLabel(p.item_category)} • {p.estimated_quantity}
                      </p>
                      <p className="text-xs text-slate-500 font-mono">
                        {p.tracking_id} • {p.locality}
                      </p>
                    </div>
                  </div>
                  <PickupStatusBadge status={p.canonical_status || p.status} />
                </Link>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-5 bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-bold text-slate-900">Recent AI Scans</h2>
            <Link to="/user/scanner" className="text-xs font-semibold text-emerald-700 hover:underline">
              New scan
            </Link>
          </div>
          {scans.length === 0 ? (
            <EmptyState
              title="No AI scans yet"
              description="Upload or capture an item photo in the AI Scanner to get disposal guidance."
            />
          ) : (
            <div className="divide-y divide-slate-100">
              {scans.slice(0, 5).map((s) => (
                <div key={s.id} className="py-3 flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <span className="text-xl">{CATEGORY_ICONS[s.final_category] || '📦'}</span>
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-slate-900 truncate">
                        {formatCategoryLabel(s.final_category)}
                      </p>
                      <p className="text-xs text-slate-500">
                        {s.manual_corrected
                          ? `Corrected from ${formatCategoryLabel(s.predicted_category)}`
                          : `Confidence: ${(s.confidence * 100).toFixed(1)}%`}
                      </p>
                    </div>
                  </div>
                  <Link
                    to="/user/pickups/new"
                    state={{ category: s.final_category, scanId: s.id }}
                    className="text-xs font-semibold px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-700 hover:bg-emerald-100 shrink-0"
                  >
                    Pickup
                  </Link>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
