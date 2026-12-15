import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';

export default function BackButton({ fallback = '/' }) {
  const navigate = useNavigate();
  const location = useLocation();
  const canGoBack = typeof window !== 'undefined' && Number(window.history.state?.idx) > 0;
  const isAtFallback = location.pathname === fallback;

  const handleBack = () => {
    if (canGoBack) {
      navigate(-1);
    } else if (!isAtFallback) {
      navigate(fallback);
    }
  };

  const disabled = !canGoBack && isAtFallback;

  return (
    <div className="mx-auto w-full max-w-7xl px-4 pt-4 sm:px-6 lg:px-8">
      <button
        type="button"
        onClick={handleBack}
        disabled={disabled}
        className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:border-emerald-300 hover:bg-emerald-50 hover:text-emerald-900 disabled:cursor-not-allowed disabled:opacity-40"
        aria-label="Go back to previous page"
      >
        <ArrowLeft className="h-4 w-4" />
        Back
      </button>
    </div>
  );
}
