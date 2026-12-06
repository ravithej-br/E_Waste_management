import React from 'react';
import { CheckCircle2, Clock, Truck, Recycle, XCircle, CalendarCheck } from 'lucide-react';
import { PickupStatusBadge } from './StatusBadge';

const STEPS = [
  { key: 'PENDING', label: 'Requested' },
  { key: 'ACCEPTED', label: 'Accepted' },
  { key: 'SCHEDULED', label: 'Scheduled' },
  { key: 'PICKED_UP', label: 'Picked Up' },
  { key: 'RECYCLED', label: 'Recycled' },
];

export default function PickupTimeline({ status, events = [] }) {
  const canonical =
    (status || '').toUpperCase() === 'REQUESTED' ? 'PENDING'
    : (status || '').toUpperCase() === 'DECLINED' ? 'REJECTED'
    : (status || '').toUpperCase() === 'COMPLETED' ? 'RECYCLED'
    : (status || 'PENDING').toUpperCase();

  const isTerminalNegative = canonical === 'REJECTED' || canonical === 'CANCELLED';
  const currentIdx = STEPS.findIndex((s) => s.key === canonical);

  const eventIcon = (st) => {
    const c = (st || '').toUpperCase();
    if (c === 'RECYCLED' || c === 'COMPLETED') return <Recycle className="w-4 h-4 text-emerald-600" />;
    if (c === 'PICKED_UP') return <Truck className="w-4 h-4 text-teal-600" />;
    if (c === 'SCHEDULED') return <CalendarCheck className="w-4 h-4 text-indigo-600" />;
    if (c === 'ACCEPTED') return <CheckCircle2 className="w-4 h-4 text-sky-600" />;
    if (c === 'REJECTED' || c === 'DECLINED' || c === 'CANCELLED') return <XCircle className="w-4 h-4 text-rose-600" />;
    return <Clock className="w-4 h-4 text-amber-600" />;
  };

  return (
    <div className="space-y-6">
      {!isTerminalNegative ? (
        <div className="grid grid-cols-5 gap-2">
          {STEPS.map((step, idx) => {
            const done = idx <= currentIdx;
            return (
              <div key={step.key} className="flex flex-col items-center text-center">
                <div
                  className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold border-2 transition-colors ${
                    done
                      ? 'bg-emerald-600 border-emerald-600 text-white'
                      : 'bg-white border-slate-300 text-slate-400'
                  }`}
                >
                  {idx + 1}
                </div>
                <span className={`mt-1.5 text-xs font-medium ${done ? 'text-slate-900' : 'text-slate-400'}`}>
                  {step.label}
                </span>
              </div>
            );
          })}
        </div>
      ) : (
        <div className="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 flex items-center justify-between">
          <span className="text-sm font-medium text-rose-800">
            This pickup request is closed with status:
          </span>
          <PickupStatusBadge status={canonical} />
        </div>
      )}

      <div>
        <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-3">
          Audit Status History
        </h4>
        {events.length === 0 ? (
          <p className="text-sm text-slate-500">No transition logs available yet.</p>
        ) : (
          <div className="space-y-3 border-l-2 border-slate-200 ml-2 pl-4">
            {events.map((ev) => (
              <div key={ev.id} className="relative">
                <div className="flex items-center justify-between gap-2 flex-wrap">
                  <div className="flex items-center gap-2">
                    {eventIcon(ev.canonical_status || ev.new_status)}
                    <PickupStatusBadge status={ev.canonical_status || ev.new_status} />
                    {ev.actor_name && (
                      <span className="text-xs text-slate-500">by {ev.actor_name}</span>
                    )}
                  </div>
                  <span className="text-xs text-slate-400">
                    {new Date(ev.timestamp).toLocaleString()}
                  </span>
                </div>
                {ev.notes && <p className="text-sm text-slate-700 mt-1">{ev.notes}</p>}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
