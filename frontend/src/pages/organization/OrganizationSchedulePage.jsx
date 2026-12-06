import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarClock, Eye } from 'lucide-react';
import { pickupsAPI } from '../../services/api';
import { CATEGORY_ICONS, formatCategoryLabel } from '../../utils/constants';
import { PickupStatusBadge } from '../../components/StatusBadge';
import { LoadingSpinner, ErrorAlert, EmptyState } from '../../components/LoadingState';

export default function OrganizationSchedulePage() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const { data } = await pickupsAPI.organizationPickups('active');
      setItems(data || []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load scheduled collections.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingSpinner message="Loading collection schedule..." />;
  if (error) return <ErrorAlert message={error} onRetry={load} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">Collection Schedule</h1>
        <p className="text-sm text-slate-600">
          Accepted, scheduled, and in-transit pickups assigned to your recycling organization.
        </p>
      </div>

      {items.length === 0 ? (
        <EmptyState
          title="No active scheduled collections"
          description="Accept an incoming pickup request to schedule a collection window."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {items.map((item) => (
            <div key={item.id} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <span className="text-3xl">{CATEGORY_ICONS[item.item_category] || '📦'}</span>
                  <div>
                    <p className="text-xs font-mono text-slate-500">{item.tracking_id}</p>
                    <h3 className="font-bold text-slate-900">
                      {formatCategoryLabel(item.item_category)} • {item.estimated_quantity}
                    </h3>
                  </div>
                </div>
                <PickupStatusBadge status={item.canonical_status || item.status} />
              </div>

              <div className="text-xs text-slate-600 space-y-1">
                <p><strong>Address:</strong> {item.address_line}</p>
                <p><strong>Phone:</strong> {item.contact_phone}</p>
                <p className="flex items-center gap-1.5 text-indigo-700 font-semibold">
                  <CalendarClock className="w-3.5 h-3.5" />
                  {item.scheduled_date
                    ? `Confirmed Slot: ${new Date(item.scheduled_date).toLocaleString()}`
                    : `Citizen Preferred: ${item.preferred_date || 'Not specified'} ${item.preferred_time || ''}`}
                </p>
              </div>

              <div className="pt-2 border-t border-slate-100 flex justify-end">
                <Link
                  to={`/organization/requests/${item.id}`}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-forest-900 hover:bg-forest-800 text-white text-xs font-semibold"
                >
                  <Eye className="w-3.5 h-3.5" />
                  Schedule / Update Status
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
