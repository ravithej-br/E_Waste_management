import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Recycle,
  LayoutDashboard,
  Camera,
  ShieldAlert,
  MapPin,
  PackagePlus,
  ClipboardList,
  User as UserIcon,
  Building2,
  CalendarClock,
  History,
  Users,
  CheckSquare,
  Layers,
  BarChart3,
  LogOut,
  Menu,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import NotificationBell from '../components/NotificationBell';

const MENU_BY_ROLE = {
  user: [
    { to: '/user/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/user/scanner', label: 'AI Scanner', icon: Camera },
    { to: '/user/guidance', label: 'Disposal Guidance', icon: ShieldAlert },
    { to: '/user/recyclers', label: 'Nearby Recyclers & Map', icon: MapPin },
    { to: '/user/pickups/new', label: 'Request Pickup', icon: PackagePlus },
    { to: '/user/pickups', label: 'My Pickups & Track', icon: ClipboardList },
    { to: '/user/profile', label: 'Profile', icon: UserIcon },
  ],
  organization: [
    { to: '/organization/dashboard', label: 'Dashboard & Stats', icon: LayoutDashboard },
    { to: '/organization/requests', label: 'Incoming & Active', icon: ClipboardList },
    { to: '/organization/schedule', label: 'Collection Schedule', icon: CalendarClock },
    { to: '/organization/history', label: 'Collection History', icon: History },
    { to: '/organization/profile', label: 'Organization Profile', icon: Building2 },
  ],
  admin: [
    { to: '/admin/dashboard', label: 'Admin Overview', icon: LayoutDashboard },
    { to: '/admin/organizations', label: 'Verify Organizations', icon: CheckSquare },
    { to: '/admin/users', label: 'User Management', icon: Users },
    { to: '/admin/pickups', label: 'All Pickups', icon: ClipboardList },
    { to: '/admin/categories', label: 'Waste Categories', icon: Layers },
    { to: '/admin/analytics', label: 'Platform Analytics', icon: BarChart3 },
  ],
};

export default function DashboardLayout() {
  const { user, role, logout } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const navigate = useNavigate();

  const navItems = MENU_BY_ROLE[role] || MENU_BY_ROLE.user;
  const roleBadge =
    role === 'admin' ? 'Administrator' : role === 'organization' ? 'Recycler Organization' : 'Citizen User';

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const SidebarContent = () => (
    <div className="flex flex-col h-full bg-forest-900 text-slate-100">
      <div className="h-16 px-5 flex items-center gap-2.5 border-b border-forest-800 shrink-0">
        <div className="w-9 h-9 rounded-xl bg-emerald-500 text-forest-950 flex items-center justify-center">
          <Recycle className="w-5 h-5" />
        </div>
        <div className="min-w-0">
          <div className="font-bold text-white leading-tight">EcoScan</div>
          <div className="text-[11px] font-medium text-emerald-300 truncate">{roleBadge}</div>
        </div>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/user/pickups'}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-emerald-500 text-forest-950 font-semibold shadow-sm'
                    : 'text-slate-200 hover:bg-forest-800 hover:text-white'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span className="truncate">{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="p-3 border-t border-forest-800 space-y-2 shrink-0">
        <div className="px-3 py-2 rounded-xl bg-forest-950/60 border border-forest-800">
          <p className="text-xs font-semibold text-white truncate">{user?.full_name}</p>
          <p className="text-[11px] text-slate-400 truncate">{user?.email}</p>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-sm font-medium text-rose-200 hover:bg-rose-950/60 hover:text-white transition-colors"
        >
          <LogOut className="w-4 h-4" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Desktop sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 border-r border-forest-800 sticky top-0 h-screen">
        <SidebarContent />
      </aside>

      {/* Mobile drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-900/50" onClick={() => setSidebarOpen(false)} />
          <div className="relative w-64 max-w-full h-full z-10 shadow-2xl">
            <button
              type="button"
              onClick={() => setSidebarOpen(false)}
              className="absolute top-4 right-3 p-1.5 rounded-lg text-slate-300 hover:text-white"
              aria-label="Close Sidebar"
            >
              <X className="w-5 h-5" />
            </button>
            <SidebarContent />
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-white border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between gap-4 sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-xl text-slate-600 hover:bg-slate-100"
              aria-label="Open Navigation"
            >
              <Menu className="w-5 h-5" />
            </button>
            <span className="text-sm font-semibold text-slate-700 hidden sm:inline">
              Smart E-Waste Management & Recycling Portal
            </span>
          </div>
          <div className="flex items-center gap-3">
            <NotificationBell />
            <div className="hidden sm:flex items-center gap-2 pl-2 border-l border-slate-200">
              <div className="w-8 h-8 rounded-full bg-emerald-100 text-emerald-800 font-bold text-xs flex items-center justify-center">
                {(user?.full_name || 'U').slice(0, 1).toUpperCase()}
              </div>
              <div className="text-right leading-tight">
                <p className="text-xs font-semibold text-slate-900">{user?.full_name}</p>
                <p className="text-[11px] text-slate-500">{roleBadge}</p>
              </div>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto animate-fade-up">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
