export const CATEGORY_LABELS = {
  battery: 'Battery',
  cfl_bulb: 'CFL / Mercury Bulb',
  keyboard: 'Keyboard & Peripherals',
  mobile_phone: 'Mobile Phone',
  monitor_crt: 'CRT Monitor / TV',
  pcb: 'Printed Circuit Board (PCB)',
  other: 'Other Electronic Waste',
};

export const CATEGORY_ICONS = {
  battery: '🔋',
  cfl_bulb: '💡',
  keyboard: '⌨️',
  mobile_phone: '📱',
  monitor_crt: '🖥️',
  pcb: '🔌',
  other: '📦',
};

export function formatCategoryLabel(slug) {
  if (!slug) return 'Unknown';
  return CATEGORY_LABELS[slug] || slug.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

export const PICKUP_STATUS_META = {
  PENDING: { label: 'Pending', bg: 'bg-amber-50', text: 'text-amber-700', border: 'border-amber-200' },
  ACCEPTED: { label: 'Accepted', bg: 'bg-sky-50', text: 'text-sky-700', border: 'border-sky-200' },
  SCHEDULED: { label: 'Scheduled', bg: 'bg-indigo-50', text: 'text-indigo-700', border: 'border-indigo-200' },
  PICKED_UP: { label: 'Picked Up', bg: 'bg-teal-50', text: 'text-teal-700', border: 'border-teal-200' },
  RECYCLED: { label: 'Recycled', bg: 'bg-emerald-50', text: 'text-emerald-700', border: 'border-emerald-200' },
  REJECTED: { label: 'Rejected', bg: 'bg-rose-50', text: 'text-rose-700', border: 'border-rose-200' },
  CANCELLED: { label: 'Cancelled', bg: 'bg-slate-100', text: 'text-slate-600', border: 'border-slate-200' },
  EXPIRED: { label: 'Expired', bg: 'bg-slate-100', text: 'text-slate-500', border: 'border-slate-200' },
};

export const HAZARD_META = {
  CRITICAL: 'bg-rose-100 text-rose-800 border-rose-200',
  HIGH: 'bg-orange-100 text-orange-800 border-orange-200',
  MODERATE: 'bg-amber-100 text-amber-800 border-amber-200',
  MEDIUM: 'bg-amber-100 text-amber-800 border-amber-200',
  LOW: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  UNKNOWN: 'bg-slate-100 text-slate-700 border-slate-200',
};

export const TIME_SLOTS = [
  '09:00 AM - 12:00 PM',
  '12:00 PM - 03:00 PM',
  '03:00 PM - 06:00 PM',
  '06:00 PM - 08:00 PM',
];

export const BENGALURU_LOCALITIES = [
  { label: 'Central Bengaluru (MG Road / Majestic)', lat: 12.9716, lon: 77.5946, pin: '560001' },
  { label: 'Koramangala 4th Block', lat: 12.9352, lon: 77.6245, pin: '560034' },
  { label: 'Indiranagar 100ft Road', lat: 12.9784, lon: 77.6408, pin: '560038' },
  { label: 'Whitefield / ITPL', lat: 12.9698, lon: 77.7500, pin: '560066' },
  { label: 'Peenya Industrial Area', lat: 13.0285, lon: 77.5197, pin: '560058' },
  { label: 'BTM Layout 2nd Stage', lat: 12.9165, lon: 77.6101, pin: '560076' },
  { label: 'Electronic City Phase 1', lat: 12.8452, lon: 77.6602, pin: '560100' },
  { label: 'Yelahanka New Town', lat: 13.1007, lon: 77.5963, pin: '560064' },
  { label: 'Jayanagar 4th Block', lat: 12.9308, lon: 77.5838, pin: '560041' },
];
