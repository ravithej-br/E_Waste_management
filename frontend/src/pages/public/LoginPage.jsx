import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { LogIn, KeyRound, AlertCircle } from 'lucide-react';
import { useAuth, getDashboardPathForRole } from '../../context/AuthContext';

const DEMO_ACCOUNTS = [
  {
    label: 'Citizen User',
    email: 'user@citizendemo.in',
    password: 'UserPassword@123',
    badge: 'USER',
  },
  {
    label: 'Verified Recycler Org',
    email: 'vendor@kspcb-demo.in',
    password: 'VendorPassword@123',
    badge: 'ORG (VERIFIED)',
  },
  {
    label: 'Pending Recycler Org',
    email: 'pending@peenya-demo.in',
    password: 'VendorPassword@123',
    badge: 'ORG (PENDING)',
  },
  {
    label: 'System Admin',
    email: 'admin@ecoscan.org',
    password: 'AdminPassword@123',
    badge: 'ADMIN',
  },
];

function getLoginErrorMessage(error) {
  if (error.code === 'PROFILE_LOAD_FAILED') {
    return 'Authentication succeeded, but your profile could not be loaded. Check the backend and try again.';
  }
  if (error.code === 'ERR_INVALID_URL') {
    return 'The backend API URL is invalid. Check VITE_API_URL in frontend/.env.';
  }

  const status = error.response?.status;
  const detailValue = error.response?.data?.detail;
  const detail = typeof detailValue === 'string' ? detailValue : null;
  if (status === 401) return 'Incorrect email/username or password.';
  if (status === 403 && /inactive|disabled/i.test(detail || '')) {
    return 'This account is inactive. Contact an administrator.';
  }
  if (status === 403) return detail || 'You are not allowed to sign in.';
  if (status === 404) {
    return 'The login API was not found. Check VITE_API_URL and confirm the backend is running.';
  }
  if ([502, 503, 504].includes(status)) {
    return 'The backend is unavailable. Start the FastAPI server and try again.';
  }
  if (status >= 500) {
    if (typeof error.response?.data === 'string') {
      return 'The backend could not be reached through the frontend proxy. Start FastAPI and try again.';
    }
    return 'The backend encountered a server error. Check its terminal output and try again.';
  }
  if (!error.response) {
    return 'Cannot reach the backend. Check VITE_API_URL and confirm FastAPI is running.';
  }
  return detail || 'Unable to sign in. Check the request and try again.';
}

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const profile = await login(identifier, password);
      navigate(getDashboardPathForRole(profile.role), { replace: true });
    } catch (err) {
      setError(getLoginErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDemoFill = (acct) => {
    setIdentifier(acct.email);
    setPassword(acct.password);
    setError(null);
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-12 grid grid-cols-1 md:grid-cols-12 gap-8 items-start">
      <div className="md:col-span-7 bg-white rounded-3xl border border-slate-200 p-7 sm:p-8 shadow-sm">
        <div className="mb-6">
          <h1 className="text-2xl font-extrabold text-slate-900">Sign In to EcoScan</h1>
          <p className="text-sm text-slate-600 mt-1">
            Access your Citizen, Recycling Organization, or Administrator dashboard.
          </p>
        </div>

        {error && (
          <div className="mb-5 rounded-xl bg-rose-50 border border-rose-200 p-3.5 flex items-start gap-2.5 text-sm text-rose-800">
            <AlertCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
              Email or Username
            </label>
            <input
              type="text"
              required
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              placeholder="e.g. user@citizendemo.in"
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
              Password
            </label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-forest-900 hover:bg-forest-800 disabled:opacity-60 text-white font-semibold py-3 text-sm transition-colors"
          >
            <LogIn className="w-4 h-4" />
            {submitting ? 'Signing In...' : 'Sign In'}
          </button>
        </form>

        <p className="text-sm text-slate-600 text-center mt-6">
          Don&apos;t have an account?{' '}
          <Link to="/register" className="font-semibold text-emerald-700 hover:underline">
            Register here
          </Link>
        </p>
      </div>

      <div className="md:col-span-5 bg-slate-100 rounded-3xl border border-slate-200 p-6 space-y-4">
        <div className="flex items-center gap-2 text-forest-900 font-bold text-sm">
          <KeyRound className="w-4 h-4 text-emerald-600" />
          Demo Credentials (Academic Evaluation)
        </div>
        <p className="text-xs text-slate-600">
          Click any demo role below to pre-fill the login form. Demo accounts are seeded for local testing only.
        </p>
        <div className="space-y-2.5">
          {DEMO_ACCOUNTS.map((acct) => (
            <button
              key={acct.email}
              type="button"
              onClick={() => handleDemoFill(acct)}
              className="w-full text-left rounded-xl bg-white border border-slate-200 hover:border-emerald-400 p-3 transition-colors"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold text-slate-900">{acct.label}</span>
                <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
                  {acct.badge}
                </span>
              </div>
              <p className="text-xs text-slate-500 font-mono mt-1">{acct.email}</p>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
