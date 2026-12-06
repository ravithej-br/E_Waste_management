import React, { useState } from 'react';
import { Link, NavLink, Outlet } from 'react-router-dom';
import { Recycle, Menu, X, ArrowRight } from 'lucide-react';
import { useAuth, getDashboardPathForRole } from '../context/AuthContext';

export default function PublicLayout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { isAuthenticated, role, user, logout } = useAuth();

  const navItems = [
    { to: '/', label: 'Home' },
    { to: '/how-it-works', label: 'How It Works' },
    { to: '/categories', label: 'E-Waste Categories' },
    { to: '/about', label: 'About Project' },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <header className="sticky top-0 z-40 bg-forest-900 text-white shadow-sm border-b border-forest-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2.5 shrink-0">
            <div className="w-9 h-9 rounded-xl bg-emerald-500 text-forest-950 flex items-center justify-center shadow-sm">
              <Recycle className="w-5 h-5" />
            </div>
            <div>
              <span className="font-bold text-lg tracking-tight text-white">EcoScan</span>
              <span className="hidden sm:inline-block ml-2 text-[11px] font-medium px-2 py-0.5 rounded-full bg-forest-800 text-emerald-300 border border-forest-700">
                Smart E-Waste Platform
              </span>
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
                      ? 'bg-forest-800 text-emerald-300'
                      : 'text-slate-200 hover:text-white hover:bg-forest-800/60'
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
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-forest-950 text-sm font-semibold transition-colors"
                >
                  {user?.full_name?.split(' ')[0] || 'Dashboard'}
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <button
                  type="button"
                  onClick={logout}
                  className="px-3 py-2 rounded-xl text-sm font-medium text-slate-200 hover:text-white hover:bg-forest-800"
                >
                  Sign Out
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/login"
                  className="px-3.5 py-2 rounded-xl text-sm font-medium text-slate-100 hover:bg-forest-800 transition-colors"
                >
                  Login
                </Link>
                <Link
                  to="/register"
                  className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-forest-950 text-sm font-semibold transition-colors shadow-sm"
                >
                  Get Started
                </Link>
              </>
            )}
          </div>

          <button
            type="button"
            onClick={() => setMobileOpen((v) => !v)}
            className="md:hidden p-2 rounded-lg text-slate-200 hover:bg-forest-800"
            aria-label="Toggle Menu"
          >
            {mobileOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>

        {mobileOpen && (
          <div className="md:hidden bg-forest-950 border-t border-forest-800 px-4 py-4 space-y-2">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `block px-3 py-2 rounded-lg text-sm font-medium ${
                    isActive ? 'bg-forest-800 text-emerald-300' : 'text-slate-200 hover:bg-forest-800'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
            <div className="pt-2 border-t border-forest-800 flex flex-col gap-2">
              {isAuthenticated ? (
                <Link
                  to={getDashboardPathForRole(role)}
                  onClick={() => setMobileOpen(false)}
                  className="w-full text-center px-4 py-2.5 rounded-xl bg-emerald-500 text-forest-950 font-semibold text-sm"
                >
                  Go to Dashboard
                </Link>
              ) : (
                <>
                  <Link
                    to="/login"
                    onClick={() => setMobileOpen(false)}
                    className="w-full text-center px-4 py-2 rounded-xl border border-forest-700 text-white text-sm font-medium"
                  >
                    Login
                  </Link>
                  <Link
                    to="/register"
                    onClick={() => setMobileOpen(false)}
                    className="w-full text-center px-4 py-2.5 rounded-xl bg-emerald-500 text-forest-950 font-semibold text-sm"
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
        <Outlet />
      </main>

      <footer className="bg-forest-950 text-slate-300 border-t border-forest-900">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 grid grid-cols-1 md:grid-cols-3 gap-8">
          <div>
            <div className="flex items-center gap-2 text-white font-bold text-base">
              <Recycle className="w-5 h-5 text-emerald-400" />
              EcoScan Smart E-Waste Platform
            </div>
            <p className="text-xs text-slate-400 mt-2 leading-relaxed">
              AI-powered e-waste identification using EfficientNet-B0 ONNX, India E-Waste Rules 2022
              guidance, OpenStreetMap recycler discovery, and role-based doorstep pickup management.
            </p>
          </div>
          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-emerald-400 mb-3">Platform Links</h4>
            <ul className="space-y-2 text-xs">
              <li><Link to="/how-it-works" className="hover:text-white">How It Works</Link></li>
              <li><Link to="/categories" className="hover:text-white">E-Waste Categories & Hazards</Link></li>
              <li><Link to="/about" className="hover:text-white">About Project & Architecture</Link></li>
              <li><Link to="/register" className="hover:text-white">Register User / Organization</Link></li>
            </ul>
          </div>
          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-emerald-400 mb-3">Compliance Disclaimer</h4>
            <p className="text-xs text-slate-400 leading-relaxed">
              Guidance is informational and aligned with India&apos;s E-Waste (Management) Rules 2022.
              Demo recycling organizations are clearly marked as academic demonstration records.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
