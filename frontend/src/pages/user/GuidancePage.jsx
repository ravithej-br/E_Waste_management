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
      <header>
        <h1 className="text-2xl font-bold text-slate-950">Disposal guidance</h1>
        <p className="mt-1 text-sm text-slate-600">Choose a category for practical handling and disposal advice.</p>
      </header>

      <div className="flex gap-2 overflow-x-auto pb-1">
        {categories.map((cat) => (
          <button
            key={cat.slug}
            type="button"
            onClick={() => setSelectedSlug(cat.slug)}
            className={`shrink-0 rounded-xl border px-3.5 py-2 text-xs font-semibold transition-colors ${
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
        <div className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
            <div className="flex items-center gap-3">
              <span className="text-3xl">{CATEGORY_ICONS[active.slug] || '📦'}</span>
              <div>
                <h2 className="text-xl font-bold text-slate-900">{active.display_name}</h2>
                {active.description && <p className="mt-1 text-sm text-slate-600">{active.description}</p>}
              </div>
            </div>
            <HazardBadge level={active.hazard_level} />
          </div>

          <div className="space-y-5">
            <section>
              <h3 className="text-sm font-semibold text-slate-900">Safe handling</h3>
              <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-slate-700">
                {(active.safe_handling || []).map((step) => <li key={step}>{step}</li>)}
              </ul>
            </section>

            {active.disposal_method && (
              <section className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-950">
                <h3 className="font-semibold">Disposal instructions</h3>
                <p className="mt-1">{active.disposal_method}</p>
              </section>
            )}

            {active.extra_care_notes && (
              <div className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900">
                <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
                <p><strong>Important safety note:</strong> {active.extra_care_notes}</p>
              </div>
            )}

            <details className="rounded-xl border border-slate-200 px-4 py-3">
              <summary className="cursor-pointer text-sm font-semibold text-slate-700">More technical information</summary>
              <div className="mt-4 space-y-4">
                {active.toxic_compounds?.length > 0 && (
                  <section>
                    <h3 className="text-xs font-semibold text-slate-700">Potentially harmful substances</h3>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {active.toxic_compounds.map((compound) => (
                        <span key={compound} className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700">{compound}</span>
                      ))}
                    </div>
                  </section>
                )}
                {active.storage_tips?.length > 0 && (
                  <section>
                    <h3 className="text-xs font-semibold text-slate-700">Storage advice</h3>
                    <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-600">
                      {active.storage_tips.map((tip) => <li key={tip}>{tip}</li>)}
                    </ul>
                  </section>
                )}
                {active.source_reference && <p className="text-xs text-slate-500">Source: {active.source_reference}</p>}
              </div>
            </details>
          </div>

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
