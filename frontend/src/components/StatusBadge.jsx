import React from 'react';
import { HAZARD_META, PICKUP_STATUS_META } from '../utils/constants';

export function PickupStatusBadge({ status }) {
  const key = (status || 'PENDING').toUpperCase();
  const mapped =
    key === 'REQUESTED' ? 'PENDING'
    : key === 'DECLINED' ? 'REJECTED'
    : key === 'COMPLETED' ? 'RECYCLED'
    : key;
  const meta = PICKUP_STATUS_META[mapped] || PICKUP_STATUS_META.PENDING;
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${meta.bg} ${meta.text} ${meta.border}`}>
      {meta.label}
    </span>
  );
}

export function HazardBadge({ level }) {
  const key = (level || 'MODERATE').toUpperCase();
  const cls = HAZARD_META[key] || HAZARD_META.MODERATE;
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${cls}`}>
      {key} HAZARD
    </span>
  );
}

export function VerificationBadge({ status, isDemoSample = false }) {
  const s = (status || 'pending').toLowerCase();
  const isApproved = s === 'approved' || s === 'verified';
  const isRejected = s === 'rejected' || s === 'suspended';
  const style = isApproved
    ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
    : isRejected
    ? 'bg-rose-50 text-rose-700 border-rose-200'
    : 'bg-amber-50 text-amber-700 border-amber-200';
  const label = isApproved ? 'Verified Recycler' : isRejected ? s.toUpperCase() : 'Pending Verification';

  return (
    <div className="inline-flex items-center gap-1.5 flex-wrap">
      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${style}`}>
        {label}
      </span>
      {isDemoSample && (
        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium bg-slate-100 text-slate-600 border border-slate-200">
          Demo Sample
        </span>
      )}
    </div>
  );
}
