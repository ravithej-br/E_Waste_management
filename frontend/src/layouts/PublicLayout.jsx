import React, { useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import { Recycle, Menu, X, ArrowRight } from 'lucide-react';
import { useAuth, getDashboardPathForRole } from '../context/AuthContext';
import BackButton from '../components/BackButton';

export default function PublicLayout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const isLoginPage = location.pathname === '/login';
  const isRegisterPage = location.pathname === '/register';
  const { isAuthenticated, role, user, logout } = useAuth();

  const navItems = [
    { to: '/', label: 'Home' },
    { to: '/how-it-works', label: 'How It Works' },
    { to: '/categories', label: 'Categories' },
    { to: '/about', label: 'About' },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-[#f7f9f7]">
      <header className="sticky top-0 z-40 border-b border-slate-200 eco-glass-nav text-slate-900 shadow-sm backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2.5 shrink-0">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-100 text-emerald-900">
              <Recycle className="w-5 h-5" />
            </div>
            <div>
            <span className="font-bold text-lg tracking-tight text-slate-950">EcoScan</span>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `px-3.5 py-2 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-emerald-50 text-emerald-900'
                      : 'text-slate-600 hover:text-slate-950 hover:bg-slate-100'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="hidden md:flex items-center gap-3">
            {isAuthenticated ? (
              <>
                <Link
                  to={getDashboardPathForRole(role)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-forest-800"
                >
                  {user?.full_name?.split(' ')[0] || 'Dashboard'}
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <button
                  type="button"
                  onClick={logout}
                  className="rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-950"
                >
                  Sign Out
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/login"
                  className="rounded-xl px-3.5 py-2 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-950"
                >
                  Login
                </Link>
                <Link
                  to="/register"
                  className="rounded-xl bg-forest-900 px-4 py-2 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-forest-800"
                >
                  Get Started
                </Link>
              </>
            )}
          </div>

          <button
            type="button"
            onClick={() => setMobileOpen((v) => !v)}
            className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 md:hidden"
            aria-label="Toggle Menu"
          >
            {mobileOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>

        {mobileOpen && (
          <div className="space-y-2 border-t border-slate-200 bg-white px-4 py-4 md:hidden">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `block px-3 py-2 rounded-lg text-sm font-medium ${
                    isActive                     ? 'bg-emerald-50 text-emerald-900' : 'text-slate-600 hover:bg-slate-100'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
            <div className="flex flex-col gap-2 border-t border-slate-200 pt-2">
              {isAuthenticated ? (
                <Link
                  to={getDashboardPathForRole(role)}
                  onClick={() => setMobileOpen(false)}
                  className="w-full rounded-xl bg-forest-900 px-4 py-2.5 text-center text-sm font-semibold text-white"
                >
                  Go to Dashboard
                </Link>
              ) : (
                <>
                  <Link
                    to="/login"
                    onClick={() => setMobileOpen(false)}
                    className="w-full rounded-xl border border-slate-300 px-4 py-2 text-center text-sm font-medium text-slate-700"
                  >
                    Login
                  </Link>
                  <Link
                    to="/register"
                    onClick={() => setMobileOpen(false)}
                    className="w-full rounded-xl bg-forest-900 px-4 py-2.5 text-center text-sm font-semibold text-white"
                  >
                    Create Account
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">
        <BackButton fallback="/" />
        <Outlet />
      </main>

      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-5 px-4 py-7 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
          <div className="max-w-md">
            <div className="flex items-center gap-2 font-bold text-slate-900">
              <Recycle className="h-5 w-5 text-emerald-700" />
              EcoScan
            </div>
            <p className="mt-1 text-xs leading-5 text-slate-500">A simpler way to identify e-waste and find responsible disposal options.</p>
          </div>
          <div className="flex items-center gap-5 text-sm font-medium text-slate-600">
            <Link to="/about" className="hover:text-emerald-800">About</Link>
            <span className="text-xs text-slate-400">© {new Date().getFullYear()} EcoScan</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
