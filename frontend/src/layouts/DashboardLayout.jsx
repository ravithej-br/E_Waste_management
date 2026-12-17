import React, { useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Recycle,
  LayoutDashboard,
  Camera,
  ClipboardList,
  User as UserIcon,
  Building2,
  History,
  Users,
  CheckSquare,
  Layers,
  BarChart3,
  LogOut,
  Menu,
  X,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import NotificationBell from '../components/NotificationBell';
import BackButton from '../components/BackButton';

const MENU_BY_ROLE = {
  user: [
    { to: '/user/dashboard', label: 'My Eco Dashboard', icon: LayoutDashboard },
    { to: '/user/scanner', label: 'Smart Waste Scanner', icon: Camera },
    { to: '/user/pickups', label: 'Collection Requests', icon: ClipboardList },
    { to: '/user/profile', label: 'Profile', icon: UserIcon },
  ],
  organization: [
    { to: '/organization/dashboard', label: 'Recycler Dashboard', icon: LayoutDashboard },
    { to: '/organization/requests', label: 'Collection Requests', icon: ClipboardList },
    { to: '/organization/history', label: 'Collection History', icon: History },
    { to: '/organization/profile', label: 'Profile', icon: Building2 },
  ],
  admin: [
    { to: '/admin/dashboard', label: 'Overview', icon: LayoutDashboard },
    { to: '/admin/organizations', label: 'Recycling Partners', icon: CheckSquare },
    { to: '/admin/users', label: 'Users', icon: Users },
    { to: '/admin/pickups', label: 'Collections', icon: ClipboardList },
    { to: '/admin/categories', label: 'Waste Categories', icon: Layers },
    { to: '/admin/analytics', label: 'Analytics', icon: BarChart3 },
  ],
};

export default function DashboardLayout() {
  const { user, role, logout } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();

  const navItems = MENU_BY_ROLE[role] || MENU_BY_ROLE.user;
  const roleBadge =
    role === 'admin' ? 'Administrator' : role === 'organization' ? 'Recycling Partner' : 'Citizen';
  const hasDetailPageBackLink = /^\/(?:user\/pickups|organization\/requests)\/[^/]+\/?$/.test(
    location.pathname,
  );

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const SidebarContent = ({ compact = false }) => (
    <div className="flex h-full flex-col bg-[#103d30] text-slate-100">
      <div className={`flex h-16 shrink-0 items-center border-b border-white/10 ${compact ? 'justify-center px-2' : 'gap-2.5 px-5'}`}>
        <Link to="/" className="flex min-w-0 items-center gap-2.5" aria-label="EcoScan home">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-emerald-400 text-forest-950">
            <Recycle className="h-5 w-5" />
          </div>
          {!compact && (
            <div className="min-w-0">
              <div className="font-bold leading-tight text-white">EcoScan</div>
              <div className="truncate text-[11px] font-medium text-emerald-200">{roleBadge}</div>
            </div>
          )}
        </Link>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
        {navItems.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/user/pickups'}
            onClick={() => setSidebarOpen(false)}
            title={compact ? label : undefined}
            className={({ isActive }) =>
              `flex items-center rounded-xl py-2.5 text-sm font-medium transition ${
                compact ? 'justify-center px-2' : 'gap-3 px-3.5'
              } ${
                isActive
                  ? 'bg-emerald-400 font-semibold text-forest-950'
                  : 'text-slate-200 hover:bg-white/10 hover:text-white'
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            {!compact && <span className="truncate">{label}</span>}
          </NavLink>
        ))}
      </nav>

      {!compact && (
        <div className="shrink-0 border-t border-white/10 p-3">
          <div className="mb-2 rounded-xl border border-white/10 bg-black/10 px-3 py-2">
            <p className="truncate text-xs font-semibold text-white">{user?.full_name}</p>
            <p className="truncate text-[11px] text-slate-300">{user?.email}</p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center justify-center gap-2 rounded-xl px-3 py-2 text-sm font-medium text-rose-100 transition hover:bg-rose-950/40 hover:text-white"
          >
            <LogOut className="h-4 w-4" />
            Sign out
          </button>
        </div>
      )}
    </div>
  );

  return (
    <div className="flex min-h-screen bg-transparent">
      <aside className={`sticky top-0 hidden h-screen shrink-0 border-r border-emerald-950/10 transition-[width] duration-200 lg:block ${sidebarCollapsed ? 'w-20' : 'w-64'}`}>
        <SidebarContent compact={sidebarCollapsed} />
        <button
          type="button"
          onClick={() => setSidebarCollapsed((collapsed) => !collapsed)}
          className="absolute -right-3 top-20 flex h-7 w-7 items-center justify-center rounded-full border border-slate-200 bg-white text-slate-600 shadow-sm hover:text-emerald-800"
          aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {sidebarCollapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
      </aside>

      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <button type="button" className="fixed inset-0 bg-slate-950/40" onClick={() => setSidebarOpen(false)} aria-label="Close navigation" />
          <div className="relative z-10 h-full w-72 max-w-[85vw] shadow-2xl">
            <button type="button" onClick={() => setSidebarOpen(false)} className="absolute right-3 top-4 z-20 rounded-lg p-1.5 text-slate-300 hover:bg-white/10" aria-label="Close navigation">
              <X className="h-5 w-5" />
            </button>
            <SidebarContent />
          </div>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-white/70 bg-white/75 px-4 backdrop-blur-xl sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button type="button" onClick={() => setSidebarOpen(true)} className="rounded-xl p-2 text-slate-600 hover:bg-slate-100 lg:hidden" aria-label="Open navigation">
              <Menu className="h-5 w-5" />
            </button>
            <span className="truncate text-sm font-semibold text-slate-700">{roleBadge}</span>
          </div>
          <div className="flex items-center gap-2">
            <NotificationBell />
            <div className="relative">
              <button
                type="button"
                onClick={() => setProfileOpen((open) => !open)}
                className="flex items-center gap-2 rounded-xl p-1.5 text-left hover:bg-slate-50"
                aria-expanded={profileOpen}
                aria-label="Open user profile menu"
              >
                <span className="flex h-8 w-8 items-center justify-center rounded-full bg-emerald-100 text-xs font-bold text-emerald-900">
                  {(user?.full_name || 'U').slice(0, 1).toUpperCase()}
                </span>
                <span className="hidden max-w-36 sm:block">
                  <span className="block truncate text-xs font-semibold text-slate-900">{user?.full_name}</span>
                  <span className="block truncate text-[11px] text-slate-500">{roleBadge}</span>
                </span>
                <ChevronDown className="hidden h-4 w-4 text-slate-400 sm:block" />
              </button>
              {profileOpen && (
                <div className="absolute right-0 mt-2 w-52 rounded-xl border border-slate-200 bg-white p-2 shadow-lg">
                  {role !== 'admin' && (
                    <Link
                      to={role === 'organization' ? '/organization/profile' : '/user/profile'}
                      onClick={() => setProfileOpen(false)}
                      className="block rounded-lg px-3 py-2 text-sm text-slate-700 hover:bg-slate-50"
                    >
                      View profile
                    </Link>
                  )}
                  <button type="button" onClick={handleLogout} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm text-rose-700 hover:bg-rose-50">
                    <LogOut className="h-4 w-4" /> Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6 lg:p-8">
          {!hasDetailPageBackLink && (
            <BackButton
              fallback={
                role === 'admin'
                  ? '/admin/dashboard'
                  : role === 'organization'
                    ? '/organization/dashboard'
                    : '/user/dashboard'
              }
            />
          )}
          <Outlet />
        </main>
      </div>
    </div>
  );
}
