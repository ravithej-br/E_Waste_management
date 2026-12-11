import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AlertCircle, Eye, EyeOff, KeyRound, Leaf, LoaderCircle, LockKeyhole, LogIn } from 'lucide-react';
import { useAuth, getDashboardPathForRole } from '../../context/AuthContext';

const DEMO_ADMIN = {
  email: 'admin@ecoscan.org',
  password: 'AdminPassword@123',
};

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
      setError(err.response?.data?.detail || 'Login failed. Please verify your credentials.');
    } finally {
      setSubmitting(false);
    }
  };

  const fillAdmin = () => {
    setIdentifier(DEMO_ADMIN.email);
    setPassword(DEMO_ADMIN.password);
    setError(null);
  };

  return (
    <div className="mx-auto grid min-h-[calc(100vh-9rem)] max-w-5xl items-center gap-8 px-4 py-10 sm:px-6 lg:grid-cols-[1fr_0.8fr] lg:px-8">
      <section className="mx-auto w-full max-w-md rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="mb-7">
          <div className="mb-5 flex h-11 w-11 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-800">
            <Leaf className="h-5 w-5" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-950">Welcome back to EcoScan</h1>
          <p className="mt-1.5 text-sm text-slate-600">Sign in to continue to your account.</p>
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
          New to EcoScan? <Link to="/register" className="font-semibold text-emerald-800 hover:underline">Create an account</Link>
        </p>
      </section>

      <aside className="mx-auto w-full max-w-md rounded-2xl border border-slate-200 bg-slate-50 p-5 sm:p-6">
        <details>
          <summary className="flex cursor-pointer list-none items-center gap-2 text-sm font-semibold text-slate-700">
            <KeyRound className="h-4 w-4 text-emerald-700" />
            Administrator demo access
            <span className="ml-auto text-xs font-medium text-slate-500">Optional</span>
          </summary>
          <div className="mt-4 border-t border-slate-200 pt-4">
            <p className="text-xs leading-5 text-slate-600">For administrator evaluation, prefill the existing demo account.</p>
            <button
              type="button"
              onClick={fillAdmin}
              className="mt-3 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-3 text-left transition hover:border-emerald-300 hover:bg-emerald-50/50"
            >
              <span className="block text-xs font-semibold text-slate-800">Fill administrator credentials</span>
              <span className="mt-1 block font-mono text-xs text-slate-500">{DEMO_ADMIN.email}</span>
              <span className="mt-1 block font-mono text-xs text-slate-500">{DEMO_ADMIN.password}</span>
            </button>
            <p className="mt-2 text-[11px] text-slate-500">Demo access is provided for administrator evaluation.</p>
          </div>
        </details>
      </aside>
    </div>
  );
}
