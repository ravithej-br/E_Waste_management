import React, { useEffect, useState } from 'react';
import { categoriesAPI } from '../../services/api';
import { CATEGORY_ICONS } from '../../utils/constants';
import { HazardBadge } from '../../components/StatusBadge';
import { LoadingSpinner, ErrorAlert } from '../../components/LoadingState';

export default function CategoriesPage() {
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const { data } = await categoriesAPI.list();
      setCategories(data || []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load waste categories.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-8">
      <div className="max-w-2xl">
        <h1 className="text-3xl font-extrabold text-slate-900">Supported E-Waste Categories & Safety Rules</h1>
        <p className="text-slate-600 mt-2 text-sm sm:text-base">
          Categories managed dynamically in the platform database, paired with India E-Waste (Management) Rules 2022
          handling protocols.
        </p>
      </div>

      {loading && <LoadingSpinner message="Loading e-waste category guidelines..." />}
      {error && <ErrorAlert message={error} onRetry={load} />}

      {!loading && !error && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {categories.map((cat) => (
            <div key={cat.id} className="rounded-2xl bg-white border border-slate-200 p-6 shadow-sm flex flex-col justify-between space-y-4">
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <span className="text-3xl">{CATEGORY_ICONS[cat.slug] || '♻️'}</span>
                    <div>
                      <h2 className="font-bold text-lg text-slate-900">{cat.display_name}</h2>
                      <p className="text-xs text-slate-500 font-mono">
                        {cat.slug} {cat.is_model_supported ? '• AI Model Supported' : '• Manual Category'}
                      </p>
                    </div>
                  </div>
                  <HazardBadge level={cat.hazard_level} />
                </div>

                {cat.description && <p className="text-sm text-slate-600">{cat.description}</p>}

                {cat.toxic_compounds?.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                      Toxic / Recoverable Compounds
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {cat.toxic_compounds.map((t) => (
                        <span key={t} className="px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 text-xs">
                          {t}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {cat.safe_handling?.length > 0 && (
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">
                      Safe Handling Checklist
                    </p>
                    <ul className="list-disc pl-5 space-y-1 text-xs text-slate-700">
                      {cat.safe_handling.map((s) => (
                        <li key={s}>{s}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>

              <div className="pt-3 border-t border-slate-100 text-xs text-slate-600 space-y-1">
                {cat.disposal_method && (
                  <p>
                    <span className="font-semibold text-forest-900">Disposal Channel: </span>
                    {cat.disposal_method}
                  </p>
                )}
                {cat.extra_care_notes && (
                  <p className="text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-2.5 mt-2">
                    <strong>Note:</strong> {cat.extra_care_notes}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
