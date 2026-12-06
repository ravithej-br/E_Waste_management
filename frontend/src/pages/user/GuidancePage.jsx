import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert, ArrowRight } from 'lucide-react';
import { categoriesAPI } from '../../services/api';
import { CATEGORY_ICONS } from '../../utils/constants';
import { HazardBadge } from '../../components/StatusBadge';
import { LoadingSpinner, ErrorAlert } from '../../components/LoadingState';

export default function GuidancePage() {
  const [categories, setCategories] = useState([]);
  const [selectedSlug, setSelectedSlug] = useState('battery');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    categoriesAPI
      .list()
      .then(({ data }) => {
        setCategories(data || []);
        if (data?.length > 0) setSelectedSlug(data[0].slug);
      })
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load guidance catalog.'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner message="Loading disposal guidance..." />;
  if (error) return <ErrorAlert message={error} />;

  const active = categories.find((c) => c.slug === selectedSlug) || categories[0];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">Safe Disposal Guidance & Hazard Rules</h1>
        <p className="text-sm text-slate-600">
          Category-by-category handling checklists grounded in India&apos;s E-Waste (Management) Rules 2022.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {categories.map((cat) => (
          <button
            key={cat.slug}
            type="button"
            onClick={() => setSelectedSlug(cat.slug)}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold border transition-colors ${
              cat.slug === active?.slug
                ? 'bg-forest-900 text-white border-forest-900'
                : 'bg-white text-slate-700 border-slate-200 hover:border-emerald-400'
            }`}
          >
            {CATEGORY_ICONS[cat.slug] || '📦'} {cat.display_name}
          </button>
        ))}
      </div>

      {active && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
            <div className="flex items-center gap-3">
              <span className="text-3xl">{CATEGORY_ICONS[active.slug] || '📦'}</span>
              <div>
                <h2 className="text-xl font-bold text-slate-900">{active.display_name}</h2>
                <p className="text-xs text-slate-500">{active.source_reference}</p>
              </div>
            </div>
            <HazardBadge level={active.hazard_level} />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-3">
              <h3 className="text-sm font-bold text-slate-900">Safe Handling Steps</h3>
              <ul className="list-disc pl-5 space-y-1.5 text-sm text-slate-700">
                {(active.safe_handling || []).map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </div>

            <div className="space-y-3">
              <h3 className="text-sm font-bold text-slate-900">Storage & Toxic Substances</h3>
              <div className="flex flex-wrap gap-1.5">
                {(active.toxic_compounds || []).map((t) => (
                  <span key={t} className="px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700 text-xs font-medium">
                    {t}
                  </span>
                ))}
              </div>
              <ul className="list-disc pl-5 space-y-1.5 text-sm text-slate-700 pt-1">
                {(active.storage_tips || []).map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </div>
          </div>

          {active.disposal_method && (
            <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-4 text-sm text-emerald-950">
              <strong>Authorized Disposal Method:</strong> {active.disposal_method}
            </div>
          )}

          {active.extra_care_notes && (
            <div className="rounded-xl bg-rose-50 border border-rose-200 p-4 flex items-start gap-2.5 text-sm text-rose-900">
              <ShieldAlert className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
              <div>
                <strong>Emergency & Extra Care:</strong> {active.extra_care_notes}
              </div>
            </div>
          )}

          <div className="flex justify-end">
            <Link
              to={`/user/recyclers?category=${encodeURIComponent(active.slug)}`}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-forest-900 hover:bg-forest-800 text-white text-sm font-semibold"
            >
              Find Recyclers Accepting This Category
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
