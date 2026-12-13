import React, { useCallback, useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  Building2,
  Check,
  CheckCircle2,
  ClipboardList,
  Edit3,
  Layers,
  RefreshCw,
  Search,
  ShieldCheck,
  Users,
  X,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useAuth } from '../../context/AuthContext';
import { adminAPI } from '../../services/api';
import { CATEGORY_LABELS, formatCategoryLabel } from '../../utils/constants';
import { PickupStatusBadge, VerificationBadge } from '../../components/StatusBadge';
import { EmptyState, ErrorAlert, LoadingSpinner } from '../../components/LoadingState';

const PANEL = 'rounded-2xl border border-slate-200 bg-white p-5 shadow-sm';
const INPUT = 'rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500';
const PIE_COLORS = ['#059669', '#0d9488', '#0284c7', '#d97706', '#dc2626', '#6366f1', '#64748b'];

function messageFrom(error, fallback) {
  const detail = error.response?.data?.detail;
  return Array.isArray(detail) ? detail.map((item) => item.msg).join(', ') : detail || fallback;
}

function StatCard({ title, value, icon: Icon, detail }) {
  return (
    <div className={PANEL}>
      <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-500">
        <span>{title}</span>
        <Icon className="h-4 w-4 text-emerald-700" />
      </div>
      <p className="mt-2 text-3xl font-extrabold text-slate-900">{value ?? 0}</p>
      {detail && <p className="mt-1 text-xs text-slate-500">{detail}</p>}
    </div>
  );
}

function AdminDashboard({ dashboard, analytics, showStats = true, showAnalytics = false }) {
  const stats = dashboard || {};
  const trends = analytics?.monthly_trends || [];
  const categories = analytics?.category_stats || [];
  const impact = analytics?.environmental_impact_estimates || {};
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-extrabold text-slate-900">Platform Overview</h1>
        <p className="text-sm text-slate-600">Live account, verification, collection and AI totals from the platform database.</p>
      </header>
      {showStats && (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard title="Pending approvals" value={stats.pending_organizations} icon={Building2} />
          <StatCard title="Total citizens" value={stats.total_users} icon={Users} />
          <StatCard title="Verified organizations" value={stats.verified_organizations} icon={ShieldCheck} />
          <StatCard title="Active pickups" value={stats.active_requests} icon={ClipboardList} />
        </div>
      )}
      {!showAnalytics && (
        <Link to="/admin/organizations" className="flex items-center justify-between gap-4 rounded-2xl border border-emerald-200 bg-emerald-50 p-5 transition hover:border-emerald-400">
          <div>
            <h2 className="font-semibold text-emerald-950">Organization approvals</h2>
            <p className="mt-1 text-sm text-emerald-900">
              {stats.pending_organizations ?? 0} applications waiting for review
            </p>
          </div>
          <span className="shrink-0 text-sm font-semibold text-emerald-900">Review <ArrowRight className="ml-1 inline h-4 w-4" /></span>
        </Link>
      )}
      {showAnalytics && <div className="grid gap-5 xl:grid-cols-2">
        <section className={PANEL}>
          <h2 className="mb-4 font-bold text-slate-900">Monthly Pickup Trends</h2>
          {trends.length ? (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={trends}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="month" />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="total_requests" name="Requests" fill="#10b981" radius={[5, 5, 0, 0]} />
                  <Bar dataKey="completed_pickups" name="Recycled" fill="#0f766e" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : <EmptyState title="No pickup data yet" description="Monthly trends will appear when requests are recorded." />}
        </section>
        <section className={PANEL}>
          <h2 className="mb-4 font-bold text-slate-900">Waste Categories</h2>
          {categories.length ? (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={categories} dataKey="requests" nameKey="label" outerRadius={95} label={({ label }) => label}>
                    {categories.map((entry, index) => <Cell key={entry.category} fill={PIE_COLORS[index % PIE_COLORS.length]} />)}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : <EmptyState title="No category data yet" description="Category distribution will appear when pickups are created." />}
        </section>
      </div>}
      {showAnalytics && (
      <section className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5">
        <h2 className="font-bold text-emerald-950">Estimated Environmental Impact</h2>
        <p className="mt-1 text-sm text-emerald-900">
          {impact.estimated_waste_diverted_kg ?? stats.total_collected_weight_kg ?? 0} kg estimated recycled
          {' · '}{impact.estimated_co2_avoided_kg ?? 0} kg CO₂e estimated avoided
        </p>
        <p className="mt-2 text-xs text-emerald-800">{impact.methodology || 'Estimates use completed pickup weights or category-average weights and documented category factors.'}</p>
        {impact.is_estimated && <span className="mt-3 inline-flex rounded-full bg-white px-2.5 py-1 text-[11px] font-semibold text-emerald-800">ESTIMATED, NOT MEASURED</span>}
      </section>
      )}
      {showAnalytics && (
      <section className={PANEL}>
        <div className="mb-3 flex items-center justify-between gap-3">
          <h2 className="font-bold text-slate-900">Organization Performance</h2>
          <Link to="/admin/organizations" className="text-xs font-semibold text-emerald-700 hover:underline">Review organizations</Link>
        </div>
        {(analytics?.organization_performance || []).length === 0 ? (
          <EmptyState title="No organization performance yet" description="Collection activity will be summarized here." />
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="text-xs uppercase text-slate-500"><tr><th className="py-2 pr-4">Organization</th><th className="py-2 pr-4">Status</th><th className="py-2 pr-4">Completed</th><th className="py-2">Est. kg</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {analytics.organization_performance.slice(0, 8).map((org) => (
                  <tr key={org.organization_id}><td className="py-2.5 pr-4 font-medium">{org.company_name}</td><td className="py-2.5 pr-4"><VerificationBadge status={org.approval_status} isDemoSample={org.is_demo_sample} /></td><td className="py-2.5 pr-4">{org.completed_pickups}</td><td className="py-2.5">{org.estimated_weight_kg}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      )}
    </div>
  );
}

function OrganizationsView({ organizations, filter, setFilter, refresh, setNotice, setError }) {
  const [busyId, setBusyId] = useState(null);
  const updateStatus = async (org, status) => {
    let rejection_reason;
    if (status === 'rejected' || status === 'suspended') {
      rejection_reason = window.prompt(`Reason for ${status} this organization:`, org.rejection_reason || '');
      if (rejection_reason === null) return;
      if (!rejection_reason.trim()) {
        setError('A reason is required to reject or suspend an organization.');
        return;
      }
    }
    if (!window.confirm(`Mark ${org.company_name} as ${status}?`)) return;
    setBusyId(org.id);
    setError(null);
    try {
      await adminAPI.verifyOrganization(org.id, { status, rejection_reason });
      setNotice(`${org.company_name} marked ${status}.`);
      await refresh();
    } catch (error) {
      setError(messageFrom(error, 'Could not update organization verification.'));
    } finally {
      setBusyId(null);
    }
  };
  return (
    <section className="space-y-4">
      <header><h1 className="text-2xl font-extrabold text-slate-900">Organization Verification</h1><p className="text-sm text-slate-600">Review registrations and authorization references before enabling discovery and collection.</p></header>
      <div className={PANEL}>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <select className={INPUT} value={filter} onChange={(e) => setFilter(e.target.value)}>
            {['pending', 'approved', 'rejected', 'suspended', 'all'].map((status) => <option key={status} value={status}>{status === 'all' ? 'All statuses' : status[0].toUpperCase() + status.slice(1)}</option>)}
          </select>
        </div>
        {!organizations.length ? <EmptyState title="No organizations found" description="Try another verification status filter." /> : (
          <div className="space-y-3">
            {organizations.map((org) => (
              <article key={org.id} className="rounded-xl border border-slate-200 p-4">
                <div className="flex flex-col justify-between gap-3 md:flex-row md:items-start">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2"><h2 className="font-bold text-slate-900">{org.company_name}</h2><VerificationBadge status={org.approval_status} isDemoSample={org.is_demo_sample} /></div>
                    <p className="text-xs text-slate-600">{org.issuing_authority}: {org.auth_number} · {org.city} {org.service_area_pin}</p>
                    <p className="text-xs text-slate-600">Submitted by {org.owner_name || 'Unknown'} ({org.owner_email || org.contact_email || 'no email'})</p>
                    <p className="text-xs text-slate-600">{org.address || 'No facility address provided'}</p>
                    <p className="text-xs text-slate-600">Accepted streams: {(org.accepted_categories || []).map(formatCategoryLabel).join(', ') || 'None specified'}</p>
                    {org.is_demo_sample && <p className="text-xs font-semibold text-amber-700">Demo sample only; not evidence of real-world authorization.</p>}
                  </div>
                  <div className="flex shrink-0 flex-wrap gap-2">
                    {org.approval_status !== 'approved' && <button type="button" disabled={busyId === org.id} onClick={() => updateStatus(org, 'approved')} className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white disabled:opacity-50"><Check className="h-3.5 w-3.5" />Approve</button>}
                    {org.approval_status !== 'rejected' && <button type="button" disabled={busyId === org.id} onClick={() => updateStatus(org, 'rejected')} className="inline-flex items-center gap-1 rounded-lg border border-rose-200 px-3 py-2 text-xs font-semibold text-rose-700 disabled:opacity-50"><X className="h-3.5 w-3.5" />Reject</button>}
                  </div>
                </div>
                {org.rejection_reason && <p className="mt-3 rounded-lg bg-amber-50 p-2 text-xs text-amber-900">Previous review: {org.rejection_reason}</p>}
              </article>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}

function UsersView({ users, role, setRole, query, setQuery, refresh, currentUser, setNotice, setError }) {
  const [search, setSearch] = useState('');
  const [busyId, setBusyId] = useState(null);
  const toggleActive = async (user) => {
    setBusyId(user.id);
    setError(null);
    try {
      await adminAPI.updateUserStatus(user.id, !user.is_active);
      setNotice(`${user.email} ${user.is_active ? 'deactivated' : 'activated'}.`);
      await refresh();
    } catch (error) {
      setError(messageFrom(error, 'Could not update user account.'));
    } finally {
      setBusyId(null);
    }
  };
  return (
    <section className="space-y-4">
      <header><h1 className="text-2xl font-extrabold text-slate-900">User Management</h1><p className="text-sm text-slate-600">Review account activity and disable or restore accounts.</p></header>
      <div className={PANEL}>
        <form className="mb-4 flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); setQuery(search); }}>
          <select className={INPUT} value={role} onChange={(e) => setRole(e.target.value)}><option value="all">All roles</option><option value="user">Citizens</option><option value="vendor">Organizations</option><option value="admin">Administrators</option></select>
          <input className={`min-w-52 flex-1 ${INPUT}`} value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search name, username or email" />
          <button className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-4 py-2 text-sm font-semibold text-white"><Search className="h-4 w-4" />Search</button>
        </form>
        {!users.length ? <EmptyState title="No accounts found" description="Try a different search or role." /> : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="text-xs uppercase text-slate-500"><tr><th className="py-2 pr-4">Account</th><th className="py-2 pr-4">Role</th><th className="py-2 pr-4">Activity</th><th className="py-2 pr-4">Status</th><th className="py-2">Action</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((user) => (
                  <tr key={user.id}>
                    <td className="py-3 pr-4"><p className="font-semibold text-slate-900">{user.full_name}</p><p className="text-xs text-slate-500">{user.email} · @{user.username}</p>{user.organization_name && <p className="text-xs text-slate-500">{user.organization_name} ({user.organization_status})</p>}</td>
                    <td className="py-3 pr-4 capitalize">{user.role === 'vendor' ? 'organization' : user.role}</td>
                    <td className="py-3 pr-4 text-xs text-slate-600">{user.pickup_count ?? 0} pickups · {user.scan_count ?? 0} scans</td>
                    <td className="py-3 pr-4"><span className={`rounded-full px-2 py-1 text-[11px] font-semibold ${user.is_active ? 'bg-emerald-50 text-emerald-800' : 'bg-rose-50 text-rose-800'}`}>{user.is_active ? 'Active' : 'Inactive'}</span></td>
                    <td className="py-3"><button type="button" disabled={busyId === user.id || user.id === currentUser?.id} onClick={() => toggleActive(user)} className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-semibold disabled:cursor-not-allowed disabled:opacity-40">{user.id === currentUser?.id ? 'Current admin' : user.is_active ? 'Deactivate' : 'Activate'}</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}

function PickupsView({ pickups, status, setStatus, category, setCategory, refresh }) {
  const visible = pickups;
  return (
    <section className="space-y-4">
      <header><h1 className="text-2xl font-extrabold text-slate-900">Pickup Monitoring</h1><p className="text-sm text-slate-600">Monitor request ownership, collection state and history without changing user or organization workflow state.</p></header>
      <div className={PANEL}>
        <div className="mb-4 flex flex-wrap gap-2">
          <select className={INPUT} value={status} onChange={(e) => setStatus(e.target.value)}><option value="all">All statuses</option>{['requested', 'accepted', 'scheduled', 'picked_up', 'completed', 'declined', 'cancelled'].map((value) => <option key={value} value={value}>{formatCategoryLabel(value)}</option>)}</select>
          <select className={INPUT} value={category} onChange={(e) => setCategory(e.target.value)}><option value="all">All categories</option>{Object.keys(CATEGORY_LABELS).map((value) => <option key={value} value={value}>{formatCategoryLabel(value)}</option>)}</select>
          <button type="button" onClick={refresh} className="inline-flex items-center gap-2 rounded-xl border border-slate-300 px-3 py-2 text-sm font-semibold"><RefreshCw className="h-4 w-4" />Refresh</button>
        </div>
        {visible.length === 0 ? <EmptyState title="No pickup requests" description="There are no requests matching the selected filters." /> : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="text-xs uppercase text-slate-500"><tr><th className="py-2 pr-4">Tracking</th><th className="py-2 pr-4">Item</th><th className="py-2 pr-4">Requester / Organization</th><th className="py-2 pr-4">Status</th><th className="py-2">Created</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {visible.filter((item) => (status === 'all' || item.status === status) && (category === 'all' || item.item_category === category)).map((item) => (
                  <tr key={item.id}>
                    <td className="py-3 pr-4 font-mono text-xs">{item.tracking_id || `#${item.id}`}</td>
                    <td className="py-3 pr-4"><p className="font-semibold">{formatCategoryLabel(item.item_category)}</p><p className="text-xs text-slate-500">{item.estimated_quantity}</p></td>
                    <td className="py-3 pr-4"><p>{item.requester_name || 'Citizen'}</p><p className="text-xs text-slate-500">{item.vendor_company || item.preferred_organization_name || 'Unassigned'}</p></td>
                    <td className="py-3 pr-4"><PickupStatusBadge status={item.canonical_status || item.status} /></td>
                    <td className="py-3 text-xs text-slate-500">{item.created_at ? new Date(item.created_at).toLocaleDateString() : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}

const newCategory = () => ({
  slug: '',
  display_name: '',
  hazard_level: 'MODERATE',
  description: '',
  toxic_compounds: '',
  safe_handling: '',
  storage_tips: '',
  disposal_method: '',
  extra_care_notes: '',
  source_reference: '',
  avg_weight_kg: '0.5',
  co2_saved_per_kg: '1.5',
  is_active: true,
});

function CategoriesView({ categories, refresh, setNotice, setError }) {
  const [editing, setEditing] = useState(null);
  const [saving, setSaving] = useState(false);
  const startEdit = (category = null) => setEditing(category ? {
    ...category,
    toxic_compounds: (category.toxic_compounds || []).join('\n'),
    safe_handling: (category.safe_handling || []).join('\n'),
    storage_tips: (category.storage_tips || []).join('\n'),
  } : newCategory());
  const save = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError(null);
    const lines = (value) => value.split('\n').map((line) => line.trim()).filter(Boolean);
    const payload = {
      ...editing,
      toxic_compounds: lines(editing.toxic_compounds),
      safe_handling: lines(editing.safe_handling),
      storage_tips: lines(editing.storage_tips),
      avg_weight_kg: Number(editing.avg_weight_kg),
      co2_saved_per_kg: Number(editing.co2_saved_per_kg),
    };
    try {
      if (editing.id) {
        const { id, slug, ...updates } = payload;
        await adminAPI.updateCategory(id, updates);
      } else {
        await adminAPI.createCategory(payload);
      }
      setEditing(null);
      setNotice('Waste category and guidance saved.');
      await refresh();
    } catch (error) {
      setError(messageFrom(error, 'Could not save this category.'));
    } finally {
      setSaving(false);
    }
  };
  const toggleActive = async (category) => {
    setError(null);
    try {
      await adminAPI.updateCategory(category.id, { is_active: !category.is_active });
      setNotice(`${category.display_name} ${category.is_active ? 'deactivated' : 'activated'}.`);
      await refresh();
    } catch (error) {
      setError(messageFrom(error, 'Could not update category.'));
    }
  };
  const field = (label, key, options = {}) => (
    <label key={key} className={options.wide ? 'block sm:col-span-2' : 'block'}>
      <span className="mb-1 block text-xs font-semibold text-slate-600">{label}</span>
      {options.multiline ? (
        <textarea rows={options.rows || 3} className={`w-full ${INPUT}`} value={editing[key] || ''} onChange={(e) => setEditing({ ...editing, [key]: e.target.value })} />
      ) : (
        <input className={`w-full ${INPUT}`} required={options.required} disabled={options.disabled} type={options.type || 'text'} step={options.step} min={options.min} value={editing[key] ?? ''} onChange={(e) => setEditing({ ...editing, [key]: e.target.value })} />
      )}
    </label>
  );
  return (
    <section className="space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-3"><div><h1 className="text-2xl font-extrabold text-slate-900">Waste Categories & Guidance</h1><p className="text-sm text-slate-600">Manage public disposal guidance and the category reference used by dashboards.</p></div><button type="button" onClick={() => startEdit()} className="rounded-xl bg-forest-900 px-4 py-2.5 text-sm font-semibold text-white">Add Category</button></header>
      {editing && (
        <form onSubmit={save} className={`${PANEL} space-y-4`}>
          <div className="flex items-center justify-between"><h2 className="font-bold">{editing.id ? `Edit ${editing.display_name}` : 'New category'}</h2><button type="button" aria-label="Close form" onClick={() => setEditing(null)}><X className="h-5 w-5" /></button></div>
          <div className="grid gap-3 sm:grid-cols-2">
            {!editing.id && field('Slug (unique)', 'slug', { required: true })}
            {field('Display name', 'display_name', { required: true })}
            {field('Hazard level', 'hazard_level', { required: true })}
            {field('Description', 'description', { multiline: true, wide: true })}
            {field('Toxic compounds (one per line)', 'toxic_compounds', { multiline: true })}
            {field('Safe handling (one per line)', 'safe_handling', { multiline: true })}
            {field('Storage tips (one per line)', 'storage_tips', { multiline: true })}
            {field('Disposal method', 'disposal_method', { multiline: true, wide: true })}
            {field('Extra care notes', 'extra_care_notes', { multiline: true, wide: true })}
            {field('Source reference', 'source_reference', { multiline: true, wide: true })}
            {field('Average weight (kg/unit)', 'avg_weight_kg', { required: true, type: 'number', step: '0.01', min: '0.01' })}
            {field('Estimated CO₂e factor (kg/kg)', 'co2_saved_per_kg', { required: true, type: 'number', step: '0.01', min: '0' })}
          </div>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={Boolean(editing.is_active)} onChange={(e) => setEditing({ ...editing, is_active: e.target.checked })} />Active in public category lists</label>
          <div className="flex gap-2"><button disabled={saving} className="rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{saving ? 'Saving…' : 'Save category'}</button><button type="button" onClick={() => setEditing(null)} className="rounded-xl border border-slate-300 px-4 py-2 text-sm">Cancel</button></div>
        </form>
      )}
      <div className={PANEL}>
        {!categories.length ? <EmptyState title="No categories configured" description="Add a category to start managing guidance." /> : (
          <div className="space-y-3">
            {categories.map((category) => (
              <article key={category.id} className="rounded-xl border border-slate-200 p-4">
                <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                  <div>
                    <div className="flex flex-wrap items-center gap-2"><h2 className="font-bold">{category.display_name}</h2><span className="rounded-full bg-slate-100 px-2 py-1 text-[10px] font-semibold uppercase text-slate-700">{category.hazard_level}</span><span className={`rounded-full px-2 py-1 text-[10px] font-semibold ${category.is_active ? 'bg-emerald-50 text-emerald-800' : 'bg-slate-100 text-slate-600'}`}>{category.is_active ? 'Active' : 'Inactive'}</span>{category.is_model_supported && <span className="rounded-full bg-blue-50 px-2 py-1 text-[10px] font-semibold text-blue-800">AI MODEL CLASS</span>}</div>
                    <p className="mt-1 text-xs text-slate-600">{category.description || category.disposal_method || 'No description'}</p>
                  </div>
                  <div className="flex shrink-0 gap-2"><button type="button" onClick={() => startEdit(category)} className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold"><Edit3 className="h-3.5 w-3.5" />Edit</button><button type="button" onClick={() => toggleActive(category)} className="rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold">{category.is_active ? 'Deactivate' : 'Activate'}</button></div>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}

export default function AdminConsolePage() {
  const location = useLocation();
  const { user } = useAuth();
  const section = location.pathname.split('/')[2] || 'dashboard';
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [orgFilter, setOrgFilter] = useState('pending');
  const [userRole, setUserRole] = useState('all');
  const [userQuery, setUserQuery] = useState('');
  const [pickupStatus, setPickupStatus] = useState('all');
  const [pickupCategory, setPickupCategory] = useState('all');
  const title = {
    dashboard: 'Overview',
    organizations: 'Organizations',
    users: 'Users',
    pickups: 'Pickups',
    categories: 'Categories',
    analytics: 'Analytics',
  }[section] || 'Overview';

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      if (section === 'dashboard') {
        const [dashboard, analytics] = await Promise.all([adminAPI.dashboard(), adminAPI.analytics()]);
        setData({ dashboard: dashboard.data, analytics: analytics.data });
      } else if (section === 'analytics') {
        const response = await adminAPI.analytics();
        setData(response.data);
      } else if (section === 'organizations') {
        const response = await adminAPI.organizations({ status_filter: orgFilter });
        setData(response.data);
      } else if (section === 'users') {
        const response = await adminAPI.users({ role: userRole, search: userQuery || undefined });
        setData(response.data);
      } else if (section === 'pickups') {
        const response = await adminAPI.pickups({ status_filter: pickupStatus, category: pickupCategory });
        setData(response.data);
      } else if (section === 'categories') {
        const response = await adminAPI.categories();
        setData(response.data);
      } else {
        setData(null);
      }
    } catch (requestError) {
      setError(messageFrom(requestError, `Failed to load administrator ${section}.`));
    } finally {
      setLoading(false);
    }
  }, [section, orgFilter, userRole, userQuery, pickupStatus, pickupCategory]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { setNotice(null); }, [section]);

  const navigation = [
    { path: '/admin/dashboard', label: 'Overview', icon: ShieldCheck },
    { path: '/admin/organizations', label: 'Organizations', icon: Building2 },
    { path: '/admin/users', label: 'Users', icon: Users },
    { path: '/admin/pickups', label: 'Pickups', icon: ClipboardList },
    { path: '/admin/categories', label: 'Categories', icon: Layers },
    { path: '/admin/analytics', label: 'Analytics', icon: Activity },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">Administration</p><h1 className="text-2xl font-extrabold text-slate-900">{title}</h1></div>
        <button type="button" onClick={load} disabled={loading} className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold disabled:opacity-50"><RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />Refresh</button>
      </div>
      <nav className="flex gap-2 overflow-x-auto pb-1">
        {navigation.map(({ path, label, icon: Icon }) => (
          <Link key={path} to={path} className={`inline-flex shrink-0 items-center gap-2 rounded-xl border px-3 py-2 text-xs font-semibold ${location.pathname === path ? 'border-forest-900 bg-forest-900 text-white' : 'border-slate-200 bg-white text-slate-700 hover:border-emerald-400'}`}><Icon className="h-4 w-4" />{label}</Link>
        ))}
      </nav>
      {notice && <div role="status" className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">{notice}</div>}
      {error && <ErrorAlert message={error} onRetry={load} />}
      {loading ? <LoadingSpinner message={`Loading ${title.toLowerCase()}…`} /> : (
        <>
          {section === 'dashboard' && <AdminDashboard dashboard={data?.dashboard} analytics={data?.analytics} />}
          {section === 'analytics' && <AdminDashboard dashboard={null} analytics={data} showStats={false} showAnalytics />}
          {section === 'organizations' && <OrganizationsView organizations={data || []} filter={orgFilter} setFilter={setOrgFilter} refresh={load} setNotice={setNotice} setError={setError} />}
          {section === 'users' && <UsersView users={data || []} role={userRole} setRole={setUserRole} query={userQuery} setQuery={setUserQuery} refresh={load} currentUser={user} setNotice={setNotice} setError={setError} />}
          {section === 'pickups' && <PickupsView pickups={data || []} status={pickupStatus} setStatus={setPickupStatus} category={pickupCategory} setCategory={setPickupCategory} refresh={load} />}
          {section === 'categories' && <CategoriesView categories={data || []} refresh={load} setNotice={setNotice} setError={setError} />}
        </>
      )}
    </div>
  );
}
