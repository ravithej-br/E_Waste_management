import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Download, Eye } from 'lucide-react';
import { pickupsAPI } from '../../services/api';
import { formatCategoryLabel } from '../../utils/constants';
import { PickupStatusBadge } from '../../components/StatusBadge';
import { LoadingSpinner, ErrorAlert, EmptyState } from '../../components/LoadingState';

export default function OrganizationHistoryPage() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const { data } = await pickupsAPI.organizationPickups('history');
      setItems(data || []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load collection history.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const exportCsv = () => {
    const header = ['Tracking ID', 'Category', 'Quantity', 'Weight (kg)', 'Status', 'Locality', 'Completed At'];
    const rows = items.map((r) => [
      r.tracking_id,
      r.item_category,
      `"${(r.estimated_quantity || '').replace(/"/g, '""')}"`,
      r.approx_weight_kg ?? '',
      r.canonical_status || r.status,
      `"${(r.locality || '').replace(/"/g, '""')}"`,
      r.completed_at || r.updated_at || '',
    ]);
    const csv = [header.join(','), ...rows.map((row) => row.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `ecoscan_collection_history_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <LoadingSpinner message="Loading collection history..." />;
  if (error) return <ErrorAlert message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Collection History</h1>
          <p className="text-sm text-slate-600">Completed, rejected, and cancelled pickups handled by your organization.</p>
        </div>
        {items.length > 0 && (
          <button
            type="button"
            onClick={exportCsv}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-800"
          >
            <Download className="w-4 h-4" /> Export CSV
          </button>
        )}
      </div>

      {items.length === 0 ? (
        <EmptyState title="No historical collections yet" description="Completed or closed requests will appear here." />
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200 overflow-x-auto shadow-sm">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Tracking ID</th>
                <th className="px-4 py-3">Category & Qty</th>
                <th className="px-4 py-3">Locality</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Updated</th>
                <th className="px-4 py-3 text-right">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono text-xs">{r.tracking_id}</td>
                  <td className="px-4 py-3">
                    <span className="font-semibold text-slate-900">{formatCategoryLabel(r.item_category)}</span>
                    <span className="text-xs text-slate-500 block">{r.estimated_quantity}</span>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-600">{r.locality} ({r.pin_code})</td>
                  <td className="px-4 py-3"><PickupStatusBadge status={r.canonical_status || r.status} /></td>
                  <td className="px-4 py-3 text-xs text-slate-500">
                    {new Date(r.completed_at || r.updated_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      to={`/organization/requests/${r.id}`}
                      className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 hover:underline"
                    >
                      <Eye className="w-3.5 h-3.5" /> View
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
