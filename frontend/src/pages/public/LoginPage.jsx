import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, Eye, EyeOff, Leaf, LoaderCircle, LockKeyhole, LogIn } from 'lucide-react';
import { useAuth, getDashboardPathForRole } from '../../context/AuthContext';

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
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (submitting) return;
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

  return (
    <div className="mx-auto grid min-h-[calc(100vh-9rem)] max-w-6xl items-center gap-8 px-4 py-10 lg:grid-cols-[1fr_0.85fr] sm:px-6 lg:grid-cols-[1fr_0.8fr] lg:px-8">
      <section className="mx-auto w-full max-w-md eco-glass eco-reveal rounded-[2rem] p-6 sm:p-9">
        <div className="mb-7">
          <div className="mb-5 flex h-11 w-11 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-800">
            <Leaf className="h-5 w-5" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-950">Welcome back</h1>
          <p className="mt-1.5 text-sm text-slate-600">Sign in to your EcoScan account and continue your recycling journey.</p>
        </div>

        {error && (
          <div role="alert" className="mb-5 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-800">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="login-identifier" className="mb-1.5 block text-sm font-medium text-slate-700">Email or username</label>
            <input
              id="login-identifier"
              type="text"
              autoComplete="username"
              required
              value={identifier}
              onChange={(event) => setIdentifier(event.target.value)}
              placeholder="Enter your email or username"
              className="w-full rounded-xl border border-slate-300 px-3.5 py-3 text-sm outline-none transition focus:border-emerald-600 focus:ring-2 focus:ring-emerald-100"
            />
          </div>

          <div>
            <label htmlFor="login-password" className="mb-1.5 block text-sm font-medium text-slate-700">Password</label>
            <div className="relative">
              <LockKeyhole className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                id="login-password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Enter your password"
                className="w-full rounded-xl border border-slate-300 py-3 pl-10 pr-12 text-sm outline-none transition focus:border-emerald-600 focus:ring-2 focus:ring-emerald-100"
              />
              <button
                type="button"
                onClick={() => setShowPassword((visible) => !visible)}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                aria-pressed={showPassword}
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-forest-900 py-3 text-sm font-semibold text-white transition hover:bg-forest-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitting ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <LogIn className="h-4 w-4" />}
            {submitting ? 'Signing in…' : 'Sign in'}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-600">
          Don’t have an account? <Link to="/register" className="font-semibold text-emerald-800 hover:underline">Create account</Link>
        </p>
      </section>

      <aside className="mx-auto w-full max-w-md eco-glass eco-float rounded-[2rem] p-6 sm:p-8">
        <h2 className="text-sm font-semibold text-slate-800">A cleaner planet starts with you</h2>
        <p className="mt-2 text-xs leading-5 text-slate-600">
          Sign in with an administrator account provisioned for this installation. Administrator credentials are not
          embedded in the application.
        </p>
      </aside>
    </div>
  );
}
