import React, { useState, useEffect } from 'react';
import { NavLink, Outlet, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { usePlant } from '../contexts/PlantContext';
import { Logo } from '../components/Logo';
import { ThemeToggle } from '../components/ThemeToggle';
import { api } from '../api/client';
import {
  LayoutDashboard,
  Cpu,
  AlertTriangle,
  Wrench,
  BarChart3,
  Boxes,
  Building2,
  Factory,
  Users,
  Settings,
  Bell,
  Search,
  ChevronDown,
  LogOut,
  Menu,
  X,
  Radio,
  Check,
} from 'lucide-react';
import type { NotificationItem } from '../types';

export const AppLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const { plants, selectedPlantId, selectedPlant, setSelectedPlantId } = usePlant();
  const navigate = useNavigate();
  const location = useLocation();

  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const [plantMenuOpen, setPlantMenuOpen] = useState(false);
  const [notifDrawerOpen, setNotifDrawerOpen] = useState(false);

  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [unreadNotifCount, setUnreadNotifCount] = useState<number>(0);
  const [activeAlertCount, setActiveAlertCount] = useState<number>(0);
  const [searchQuery, setSearchQuery] = useState('');

  const loadNotificationsAndAlerts = async () => {
    try {
      const notifRes = await api.notifications.list(1, 15);
      setNotifications(notifRes.items || []);
      const unreadRes = await api.notifications.getUnreadCount();
      setUnreadNotifCount(unreadRes.unread_count || 0);
      const summary = await api.dashboard.getSummary();
      setActiveAlertCount(summary.active_alerts_count || 0);
    } catch (e) {
      // quiet error on background poll
    }
  };

  // Fetch quick notification/alert counts
  useEffect(() => {
    loadNotificationsAndAlerts();
  }, [location.pathname]);

  const handleMarkAsRead = async (id: number) => {
    try {
      await api.notifications.markAsRead(id);
      loadNotificationsAndAlerts();
    } catch (e) {
      console.warn('Failed to mark notification as read', e);
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await api.notifications.markAllRead();
      loadNotificationsAndAlerts();
    } catch (e) {
      console.warn('Failed to mark all notifications as read', e);
    }
  };

  const navLinks = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/machines', label: 'Machines', icon: Cpu },
    {
      to: '/alerts',
      label: 'Alerts',
      icon: AlertTriangle,
      badge: activeAlertCount > 0 ? activeAlertCount : undefined,
    },
    { to: '/maintenance', label: 'Maintenance', icon: Wrench },
    { to: '/analytics', label: 'Analytics', icon: BarChart3 },
    { to: '/models', label: 'Models', icon: Boxes },
    { to: '/companies', label: 'Companies', icon: Building2 },
    { to: '/plants', label: 'Plants', icon: Factory },
    { to: '/users', label: 'Users', icon: Users },
    { to: '/settings', label: 'Settings', icon: Settings },
  ];

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    navigate(`/machines?search=${encodeURIComponent(searchQuery.trim())}`);
  };

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-[#0b1329] text-slate-900 dark:text-slate-100 flex flex-col md:flex-row transition-colors duration-200">
      {/* Mobile Sidebar Overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 md:hidden backdrop-blur-sm"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* LEFT SIDEBAR (Dark Navy/Slate in Dark Mode, Crisp Light in Light Mode) */}
      <aside
        className={`fixed md:sticky top-0 left-0 z-50 h-screen w-64 bg-white dark:bg-[#0a0f1d] border-r border-slate-200 dark:border-slate-800/80 flex flex-col justify-between transition-transform duration-300 md:translate-x-0 ${
          sidebarOpen ? 'translate-x-0 shadow-2xl' : '-translate-x-full'
        }`}
      >
        <div>
          {/* Logo & Brand Header */}
          <div className="h-16 px-6 flex items-center justify-between border-b border-slate-200 dark:border-slate-800/80">
            <NavLink to="/dashboard" onClick={() => setSidebarOpen(false)}>
              <Logo size="sm" />
            </NavLink>
            <button
              onClick={() => setSidebarOpen(false)}
              className="md:hidden p-1.5 rounded-lg text-slate-400 hover:text-white"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Navigation Links */}
          <nav className="p-3 space-y-1 overflow-y-auto max-h-[calc(100vh-160px)]">
            {navLinks.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setSidebarOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                      isActive
                        ? 'bg-blue-600 text-white shadow-md shadow-blue-500/20'
                        : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800/60'
                    }`
                  }
                >
                  <div className="flex items-center gap-3">
                    <Icon className="w-4 h-4" />
                    <span>{item.label}</span>
                  </div>

                  {item.badge !== undefined && (
                    <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-rose-500 text-white font-mono">
                      {item.badge}
                    </span>
                  )}
                </NavLink>
              );
            })}
          </nav>
        </div>

        {/* Bottom Facility Live Status Card */}
        <div className="p-4 border-t border-slate-200 dark:border-slate-800/80">
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-[#131d36] border border-slate-200 dark:border-slate-800/80 flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="relative flex items-center justify-center">
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse" />
              </div>
              <div className="truncate">
                <p className="text-xs font-semibold text-slate-900 dark:text-white truncate">
                  {selectedPlant ? selectedPlant.name : 'Plant 01'}
                </p>
                <p className="text-[11px] text-emerald-600 dark:text-emerald-400 font-mono">Live Monitoring</p>
              </div>
            </div>
            <Radio className="w-4 h-4 text-emerald-500" />
          </div>
        </div>
      </aside>

      {/* MAIN CONTENT AREA */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* GLOBAL HEADER */}
        <header className="sticky top-0 z-30 h-16 bg-white/90 dark:bg-[#0b1329]/90 backdrop-blur-md border-b border-slate-200 dark:border-slate-800/80 px-4 md:px-8 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            {/* Mobile Sidebar Hamburger */}
            <button
              onClick={() => setSidebarOpen(true)}
              className="md:hidden p-2 rounded-lg text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
            >
              <Menu className="w-5 h-5" />
            </button>

            {/* Plant Selector Dropdown */}
            <div className="relative">
              <button
                onClick={() => setPlantMenuOpen(!plantMenuOpen)}
                className="flex items-center gap-2.5 px-3 py-1.5 rounded-xl bg-slate-100 dark:bg-[#131d36] border border-slate-200 dark:border-slate-700/60 text-xs font-semibold text-slate-800 dark:text-slate-200 hover:bg-slate-200/60 dark:hover:bg-slate-800 transition-colors"
              >
                <span className="w-2 h-2 rounded-full bg-emerald-500" />
                <span>{selectedPlant ? selectedPlant.name : 'All Facilities'}</span>
                <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
              </button>

              {plantMenuOpen && (
                <div className="absolute left-0 mt-2 w-56 rounded-xl bg-white dark:bg-[#131d36] border border-slate-200 dark:border-slate-800 shadow-xl py-1 z-50">
                  <div className="px-3 py-2 text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                    Select Facility
                  </div>
                  {plants.map((p) => (
                    <button
                      key={p.id}
                      onClick={() => {
                        setSelectedPlantId(p.id);
                        setPlantMenuOpen(false);
                      }}
                      className="w-full flex items-center justify-between px-3 py-2 text-xs font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 text-left"
                    >
                      <span>{p.name}</span>
                      {selectedPlantId === p.id && <Check className="w-3.5 h-3.5 text-blue-500" />}
                    </button>
                  ))}
                  {plants.length === 0 && (
                    <div className="px-3 py-2 text-xs text-slate-500">No facilities found</div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Search Bar matching visual reference */}
          <form
            onSubmit={handleSearchSubmit}
            className="hidden lg:flex items-center flex-1 max-w-md relative"
          >
            <Search className="w-4 h-4 absolute left-3.5 text-slate-400" />
            <input
              type="text"
              placeholder="Search machines, telemetry, alerts..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-10 pr-4 py-1.5 rounded-xl bg-slate-100 dark:bg-[#131d36] border border-slate-200 dark:border-slate-800 text-xs text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/40 transition-all"
            />
          </form>

          {/* Header Right Actions */}
          <div className="flex items-center gap-3">
            {/* Notification Bell */}
            <button
              onClick={() => {
                setNotifDrawerOpen(!notifDrawerOpen);
                if (!notifDrawerOpen) loadNotificationsAndAlerts();
              }}
              className="relative p-2 rounded-xl text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
              title="Notifications"
            >
              <Bell className="w-5 h-5" />
              {unreadNotifCount > 0 && (
                <span className="absolute top-1 right-1 w-4 h-4 rounded-full bg-blue-600 text-white text-[10px] font-bold flex items-center justify-center font-mono shadow-sm">
                  {unreadNotifCount > 9 ? '9+' : unreadNotifCount}
                </span>
              )}
            </button>

            {/* Theme Toggle */}
            <ThemeToggle />

            {/* User Profile Menu */}
            <div className="relative">
              <button
                onClick={() => setUserMenuOpen(!userMenuOpen)}
                className="flex items-center gap-2.5 p-1 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
              >
                <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-blue-600 to-cyan-500 flex items-center justify-center text-white text-xs font-bold font-mono">
                  {user ? user.full_name.charAt(0).toUpperCase() : 'A'}
                </div>
                <div className="hidden sm:block text-left text-xs">
                  <p className="font-semibold text-slate-900 dark:text-white truncate max-w-[100px]">
                    {user ? user.full_name : 'Admin User'}
                  </p>
                  <p className="text-[10px] text-slate-500 dark:text-slate-400 uppercase">
                    {user ? user.role : 'ADMIN'}
                  </p>
                </div>
                <ChevronDown className="w-3.5 h-3.5 text-slate-400 hidden sm:block" />
              </button>

              {userMenuOpen && (
                <div className="absolute right-0 mt-2 w-48 rounded-xl bg-white dark:bg-[#131d36] border border-slate-200 dark:border-slate-800 shadow-xl py-1 z-50">
                  <div className="px-4 py-2 border-b border-slate-100 dark:border-slate-800">
                    <p className="text-xs font-semibold text-slate-900 dark:text-white truncate">
                      {user?.full_name}
                    </p>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400 truncate">
                      {user?.email}
                    </p>
                  </div>

                  <button
                    onClick={() => {
                      setUserMenuOpen(false);
                      navigate('/settings');
                    }}
                    className="w-full flex items-center gap-2 px-4 py-2 text-xs text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 text-left"
                  >
                    <Settings className="w-3.5 h-3.5" />
                    <span>Settings</span>
                  </button>

                  <button
                    onClick={() => {
                      setUserMenuOpen(false);
                      logout();
                      navigate('/login');
                    }}
                    className="w-full flex items-center gap-2 px-4 py-2 text-xs text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/30 text-left"
                  >
                    <LogOut className="w-3.5 h-3.5" />
                    <span>Sign Out</span>
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* NOTIFICATION DRAWER / SLIDEOUT */}
        {notifDrawerOpen && (
          <div className="fixed inset-y-0 right-0 z-50 w-80 sm:w-96 bg-white dark:bg-[#131d36] border-l border-slate-200 dark:border-slate-800 shadow-2xl p-6 flex flex-col justify-between">
            <div className="flex-1 flex flex-col min-h-0">
              <div className="flex items-center justify-between pb-4 border-b border-slate-100 dark:border-slate-800">
                <div className="flex items-center gap-2">
                  <Bell className="w-4 h-4 text-blue-500" />
                  <h3 className="font-bold text-sm text-slate-900 dark:text-white">Notifications</h3>
                  {unreadNotifCount > 0 ? (
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-500/15 text-blue-500 border border-blue-500/20">
                      {unreadNotifCount} unread
                    </span>
                  ) : (
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 text-emerald-500">
                      All caught up
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  {unreadNotifCount > 0 && (
                    <button
                      onClick={handleMarkAllRead}
                      className="text-[11px] text-blue-500 hover:underline font-semibold"
                    >
                      Mark all read
                    </button>
                  )}
                  <button
                    onClick={() => setNotifDrawerOpen(false)}
                    className="p-1 rounded-lg text-slate-400 hover:text-white"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              </div>

              <div className="mt-4 space-y-3 overflow-y-auto flex-1 pr-1">
                {notifications.length === 0 ? (
                  <div className="py-12 text-center text-xs text-slate-500 space-y-2">
                    <Bell className="w-8 h-8 text-slate-300 dark:text-slate-700 mx-auto" />
                    <p>No operational notifications generated yet.</p>
                  </div>
                ) : (
                  notifications.map((n) => (
                    <div
                      key={n.id}
                      onClick={() => !n.is_read && handleMarkAsRead(n.id)}
                      className={`p-3 rounded-xl border text-xs space-y-1.5 transition-all cursor-pointer ${
                        !n.is_read
                          ? 'bg-blue-50/50 dark:bg-blue-950/20 border-blue-200 dark:border-blue-900/60 shadow-sm'
                          : 'bg-slate-50/80 dark:bg-slate-800/40 border-slate-200/80 dark:border-slate-800'
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-1.5">
                          <span className="px-1.5 py-0.5 rounded text-[10px] font-bold font-mono bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300">
                            IN-APP
                          </span>
                          {n.event_type && (
                            <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                              {n.event_type.replace(/_/g, ' ')}
                            </span>
                          )}
                          {!n.is_read && (
                            <span className="w-2 h-2 rounded-full bg-blue-500 animate-pulse" title="Unread" />
                          )}
                        </div>
                        <span className="text-[10px] text-slate-400">
                          {n.created_at ? new Date(n.created_at).toLocaleTimeString() : ''}
                        </span>
                      </div>
                      <p className="text-slate-800 dark:text-slate-200 font-medium leading-relaxed">
                        {n.message}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </div>

            <div className="space-y-2 pt-4 border-t border-slate-100 dark:border-slate-800 mt-3">
              <div className="flex gap-2">
                <button
                  onClick={() => {
                    setNotifDrawerOpen(false);
                    navigate('/settings');
                  }}
                  className="flex-1 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 text-xs font-semibold text-center transition-colors border border-slate-200 dark:border-slate-700 cursor-pointer"
                >
                  ⚙️ Notification Settings
                </button>
                <button
                  onClick={() => {
                    setNotifDrawerOpen(false);
                    navigate('/alerts');
                  }}
                  className="flex-1 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold text-center transition-colors shadow-sm cursor-pointer"
                >
                  View Alerts ({activeAlertCount})
                </button>
              </div>
            </div>
          </div>
        )}

        {/* MAIN OUTLET FOR PAGES */}
        <main className="flex-1 p-4 md:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
