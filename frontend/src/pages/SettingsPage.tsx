import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useTheme } from '../contexts/ThemeContext';
import { api } from '../api/client';
import type { NotificationItem, NotificationPreferences } from '../types';
import {
  User,
  Moon,
  Sun,
  Bell,
  Shield,
  CheckCircle2,
  Send,
  AlertCircle,
  Clock,
  Info,
  Check,
  Sliders,
} from 'lucide-react';

export const SettingsPage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const { theme, toggleTheme } = useTheme();

  const [activeTab, setActiveTab] = useState<'notifications' | 'profile' | 'appearance' | 'security'>('notifications');

  // Admin Test Notification State (In-App only)
  const [testMessage, setTestMessage] = useState<string>(
    'System Test: Bearing vibration alert verification in In-App Notification Feed.'
  );
  const [testSending, setTestSending] = useState<boolean>(false);
  const [testSummaryMessage, setTestSummaryMessage] = useState<string | null>(null);
  const [testError, setTestError] = useState<string | null>(null);

  // Notification Preferences State (In-App only)
  const [prefInApp, setPrefInApp] = useState<boolean>(true);
  const [prefCriticalRisk, setPrefCriticalRisk] = useState<boolean>(true);
  const [prefDeadlineApproaching, setPrefDeadlineApproaching] = useState<boolean>(true);
  const [prefDeadlineExceeded, setPrefDeadlineExceeded] = useState<boolean>(true);
  const [prefNewWorkOrder, setPrefNewWorkOrder] = useState<boolean>(true);
  const [prefAlertEscalation, setPrefAlertEscalation] = useState<boolean>(true);
  const [savingPrefs, setSavingPrefs] = useState<boolean>(false);
  const [prefSuccess, setPrefSuccess] = useState<string | null>(null);
  const [prefError, setPrefError] = useState<string | null>(null);

  // Profile Edit State
  const [fullName, setFullName] = useState<string>('');
  const [savingProfile, setSavingProfile] = useState<boolean>(false);
  const [profileSuccess, setProfileSuccess] = useState<string | null>(null);
  const [profileError, setProfileError] = useState<string | null>(null);

  // Notification Log Feed
  const [notifHistory, setNotifHistory] = useState<NotificationItem[]>([]);
  const [historyLoading, setHistoryLoading] = useState<boolean>(false);

  useEffect(() => {
    if (user) {
      setFullName(user.full_name || '');
      const p: NotificationPreferences = user.notification_preferences || {};
      setPrefInApp(p.channels?.in_app ?? true);
      setPrefCriticalRisk(p.events?.critical_risk ?? true);
      setPrefDeadlineApproaching(p.events?.maintenance_approaching ?? true);
      setPrefDeadlineExceeded(p.events?.maintenance_exceeded ?? true);
      setPrefNewWorkOrder(p.events?.new_work_order ?? true);
      setPrefAlertEscalation(p.events?.alert_escalation ?? true);
    }
  }, [user]);

  const loadNotifications = async () => {
    setHistoryLoading(true);
    try {
      const res = await api.notifications.list(1, 20);
      setNotifHistory(res.items || []);
    } catch (e) {
      console.warn('Failed to fetch notification history', e);
    } finally {
      setHistoryLoading(false);
    }
  };

  useEffect(() => {
    loadNotifications();
  }, []);

  const handleSendTestNotification = async (e: React.FormEvent) => {
    e.preventDefault();
    setTestError(null);
    setTestSummaryMessage(null);

    if (!testMessage.trim()) {
      setTestError('Notification message is required.');
      return;
    }

    setTestSending(true);
    try {
      const res = await api.notifications.sendTest({
        channels: ['IN_APP'],
        message: testMessage.trim(),
      });
      setTestSummaryMessage(res.message);
      loadNotifications();
    } catch (err: any) {
      setTestError(err?.message || 'Failed to dispatch test notification.');
    } finally {
      setTestSending(false);
    }
  };

  const handleSavePreferences = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingPrefs(true);
    setPrefSuccess(null);
    setPrefError(null);

    const newPreferences: NotificationPreferences = {
      channels: {
        in_app: prefInApp,
      },
      events: {
        critical_risk: prefCriticalRisk,
        maintenance_approaching: prefDeadlineApproaching,
        maintenance_exceeded: prefDeadlineExceeded,
        new_work_order: prefNewWorkOrder,
        alert_escalation: prefAlertEscalation,
      },
    };

    try {
      await api.auth.updateProfile({
        notification_preferences: newPreferences,
      });
      await refreshUser();
      setPrefSuccess('In-App notification preferences saved.');
    } catch (err: any) {
      setPrefError(err?.message || 'Failed to save notification preferences.');
    } finally {
      setSavingPrefs(false);
    }
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    setProfileSuccess(null);
    setProfileError(null);

    try {
      await api.auth.updateProfile({
        full_name: fullName.trim(),
      });
      await refreshUser();
      setProfileSuccess('Profile information updated successfully.');
    } catch (err: any) {
      setProfileError(err?.message || 'Failed to update profile.');
    } finally {
      setSavingProfile(false);
    }
  };

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          System & Account Settings
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Configure In-App notification preferences, profile information, and theme settings
        </p>
      </div>

      {/* Tabs */}
      <div className="border-b border-slate-200 dark:border-slate-800 flex items-center gap-2 text-xs font-bold overflow-x-auto">
        <button
          onClick={() => setActiveTab('notifications')}
          className={`flex items-center gap-2 px-4 py-3 border-b-2 transition-all whitespace-nowrap cursor-pointer ${
            activeTab === 'notifications'
              ? 'border-blue-500 text-blue-600 dark:text-blue-400'
              : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          <Bell className="w-4 h-4 text-blue-500" />
          In-App Notifications
        </button>

        <button
          onClick={() => setActiveTab('profile')}
          className={`flex items-center gap-2 px-4 py-3 border-b-2 transition-all whitespace-nowrap cursor-pointer ${
            activeTab === 'profile'
              ? 'border-blue-500 text-blue-600 dark:text-blue-400'
              : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          <User className="w-4 h-4 text-blue-500" />
          Profile
        </button>

        <button
          onClick={() => setActiveTab('appearance')}
          className={`flex items-center gap-2 px-4 py-3 border-b-2 transition-all whitespace-nowrap cursor-pointer ${
            activeTab === 'appearance'
              ? 'border-blue-500 text-blue-600 dark:text-blue-400'
              : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          {theme === 'dark' ? <Moon className="w-4 h-4 text-blue-400" /> : <Sun className="w-4 h-4 text-amber-500" />}
          Appearance & Theme
        </button>

        <button
          onClick={() => setActiveTab('security')}
          className={`flex items-center gap-2 px-4 py-3 border-b-2 transition-all whitespace-nowrap cursor-pointer ${
            activeTab === 'security'
              ? 'border-blue-500 text-blue-600 dark:text-blue-400'
              : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          <Shield className="w-4 h-4 text-blue-500" />
          API & Security
        </button>
      </div>

      {/* 1. IN-APP NOTIFICATIONS TAB */}
      {activeTab === 'notifications' && (
        <div className="space-y-6">
          {/* Status Card */}
          <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex items-start justify-between gap-4">
            <div className="flex items-start gap-3">
              <div className="w-10 h-10 rounded-xl bg-emerald-500/10 text-emerald-500 flex items-center justify-center shrink-0">
                <Bell className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  In-App Notification Center
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 text-emerald-500 inline-flex items-center gap-1">
                    <CheckCircle2 className="w-3 h-3" /> Active
                  </span>
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                  All alerts, risk escalations, and recovery events are delivered directly to your In-App Notification Feed and header bell drawer.
                </p>
              </div>
            </div>
          </div>

          {/* Notification Preferences */}
          <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm space-y-4">
            <div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Sliders className="w-4 h-4 text-blue-500" />
                In-App Notification Preferences
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                Choose which equipment events create In-App notifications for your account.
              </p>
            </div>

            {prefSuccess && (
              <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-700 dark:text-emerald-400 text-xs font-semibold flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>{prefSuccess}</span>
              </div>
            )}

            {prefError && (
              <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs font-semibold flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{prefError}</span>
              </div>
            )}

            <form onSubmit={handleSavePreferences} className="space-y-4 text-xs">
              <label className="flex items-center gap-3 p-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/40 cursor-pointer">
                <input
                  type="checkbox"
                  checked={prefInApp}
                  onChange={(e) => setPrefInApp(e.target.checked)}
                  className="w-4 h-4 text-blue-600 rounded"
                />
                <div>
                  <span className="font-bold text-slate-900 dark:text-white block">Enable In-App Notifications</span>
                  <span className="text-[11px] text-slate-500">Show unread badges and alerts in the notification bell drawer</span>
                </div>
              </label>

              <div>
                <h4 className="font-bold text-slate-800 dark:text-slate-200 mb-2">Event Triggers</h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  <label className="flex items-center gap-2.5 p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/40 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={prefCriticalRisk}
                      onChange={(e) => setPrefCriticalRisk(e.target.checked)}
                      className="w-4 h-4 text-blue-600 rounded"
                    />
                    <span className="font-semibold text-slate-800 dark:text-slate-200">Critical Failure Risk</span>
                  </label>

                  <label className="flex items-center gap-2.5 p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/40 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={prefDeadlineApproaching}
                      onChange={(e) => setPrefDeadlineApproaching(e.target.checked)}
                      className="w-4 h-4 text-blue-600 rounded"
                    />
                    <span className="font-semibold text-slate-800 dark:text-slate-200">Maintenance Window Approaching</span>
                  </label>

                  <label className="flex items-center gap-2.5 p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/40 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={prefDeadlineExceeded}
                      onChange={(e) => setPrefDeadlineExceeded(e.target.checked)}
                      className="w-4 h-4 text-blue-600 rounded"
                    />
                    <span className="font-semibold text-slate-800 dark:text-slate-200">Maintenance Overdue</span>
                  </label>

                  <label className="flex items-center gap-2.5 p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/40 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={prefNewWorkOrder}
                      onChange={(e) => setPrefNewWorkOrder(e.target.checked)}
                      className="w-4 h-4 text-blue-600 rounded"
                    />
                    <span className="font-semibold text-slate-800 dark:text-slate-200">New Work Order</span>
                  </label>

                  <label className="flex items-center gap-2.5 p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/40 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={prefAlertEscalation}
                      onChange={(e) => setPrefAlertEscalation(e.target.checked)}
                      className="w-4 h-4 text-blue-600 rounded"
                    />
                    <span className="font-semibold text-slate-800 dark:text-slate-200">Alert Escalation</span>
                  </label>
                </div>
              </div>

              <div className="flex items-center justify-end">
                <button
                  type="submit"
                  disabled={savingPrefs}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 font-bold text-xs shadow-sm hover:opacity-90 transition-all cursor-pointer"
                >
                  <Check className="w-3.5 h-3.5" />
                  {savingPrefs ? 'Saving...' : 'Save Preferences'}
                </button>
              </div>
            </form>
          </div>

          {/* Admin Test In-App Notification */}
          {user?.role === 'ADMIN' && (
            <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm space-y-4">
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  <Send className="w-4 h-4 text-blue-500" />
                  Send Test In-App Notification
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  Send a sample notification directly to your In-App feed to verify real-time alert delivery.
                </p>
              </div>

              {testSummaryMessage && (
                <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-700 dark:text-emerald-400 text-xs font-semibold flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  <span>{testSummaryMessage}</span>
                </div>
              )}

              {testError && (
                <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs font-semibold flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{testError}</span>
                </div>
              )}

              <form onSubmit={handleSendTestNotification} className="space-y-3 text-xs">
                <textarea
                  rows={2}
                  value={testMessage}
                  onChange={(e) => setTestMessage(e.target.value)}
                  required
                  placeholder="Enter In-App test message..."
                  className="w-full px-3 py-2 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white text-xs focus:ring-2 focus:ring-blue-500 outline-none"
                />
                <div className="flex justify-end">
                  <button
                    type="submit"
                    disabled={testSending}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs shadow-md shadow-blue-500/20 disabled:opacity-50 cursor-pointer"
                  >
                    <Send className="w-3.5 h-3.5" />
                    {testSending ? 'Sending...' : 'Send Test Notification'}
                  </button>
                </div>
              </form>
            </div>
          )}

          {/* Recent In-App Notifications Log */}
          <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Clock className="w-4 h-4 text-blue-500" />
                Recent In-App Notifications ({notifHistory.length})
              </h3>
              <button
                type="button"
                onClick={loadNotifications}
                className="text-xs text-blue-500 hover:underline font-semibold cursor-pointer"
              >
                Refresh
              </button>
            </div>

            {historyLoading ? (
              <div className="py-8 text-center text-xs text-slate-400">Loading notifications...</div>
            ) : notifHistory.length === 0 ? (
              <div className="py-8 text-center text-xs text-slate-500">
                No In-App notifications recorded yet.
              </div>
            ) : (
              <div className="divide-y divide-slate-100 dark:divide-slate-800 rounded-xl border border-slate-200 dark:border-slate-800 overflow-hidden text-xs">
                {notifHistory.map((n) => (
                  <div key={n.id} className="p-3.5 flex items-start justify-between gap-3 bg-white dark:bg-slate-900/40">
                    <div className="flex items-start gap-3">
                      <div className="p-1.5 rounded-lg bg-blue-500/10 text-blue-500 mt-0.5 shrink-0">
                        <Bell className="w-4 h-4" />
                      </div>
                      <div className="space-y-1">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-500/10 text-blue-500">
                            IN-APP
                          </span>
                          {!n.is_read && (
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-600 text-white">
                              Unread
                            </span>
                          )}
                        </div>
                        <p className="text-slate-700 dark:text-slate-300 text-xs leading-relaxed">
                          {n.message}
                        </p>
                      </div>
                    </div>
                    <span className="text-[10px] text-slate-400 shrink-0 font-mono">
                      {n.created_at ? new Date(n.created_at).toLocaleTimeString() : ''}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* 2. PROFILE TAB */}
      {activeTab === 'profile' && (
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm space-y-4 text-xs">
          <div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Info className="w-4 h-4 text-blue-500" />
              Account Profile
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Manage your display name and review your organization role.
            </p>
          </div>

          {profileSuccess && (
            <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-700 dark:text-emerald-400 text-xs font-semibold flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{profileSuccess}</span>
            </div>
          )}

          {profileError && (
            <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs font-semibold flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{profileError}</span>
            </div>
          )}

          <form onSubmit={handleSaveProfile} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-slate-700 dark:text-slate-300 font-semibold block mb-1">
                  Full Name
                </label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white font-medium focus:ring-2 focus:ring-blue-500 outline-none"
                />
              </div>

              <div>
                <label className="text-slate-700 dark:text-slate-300 font-semibold block mb-1">
                  Email Address
                </label>
                <input
                  type="email"
                  disabled
                  value={user?.email || ''}
                  className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-800 text-slate-500 font-medium cursor-not-allowed"
                />
              </div>

              <div>
                <label className="text-slate-700 dark:text-slate-300 font-semibold block mb-1">
                  Assigned Role
                </label>
                <input
                  disabled
                  value={user?.role || ''}
                  className="w-full px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-800 text-slate-500 font-mono cursor-not-allowed"
                />
              </div>
            </div>

            <div className="flex items-center justify-end">
              <button
                type="submit"
                disabled={savingProfile}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs shadow-md shadow-blue-500/20 transition-all cursor-pointer"
              >
                <Check className="w-3.5 h-3.5" />
                {savingProfile ? 'Updating...' : 'Save Profile'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* 3. APPEARANCE TAB */}
      {activeTab === 'appearance' && (
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm space-y-6">
          <div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Color Theme</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Select between industrial deep charcoal Dark Mode (default) or crisp high-contrast Light Mode.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div
              onClick={() => {
                if (theme !== 'dark') toggleTheme();
              }}
              className={`p-5 rounded-2xl border-2 cursor-pointer transition-all ${
                theme === 'dark'
                  ? 'border-blue-500 bg-slate-950 text-white shadow-lg shadow-blue-500/10'
                  : 'border-slate-200 dark:border-slate-800 bg-slate-950/80 text-slate-400 hover:border-slate-600'
              }`}
            >
              <div className="flex items-center justify-between mb-3">
                <div className="p-2 rounded-xl bg-blue-500/20 text-blue-400">
                  <Moon className="w-5 h-5" />
                </div>
                {theme === 'dark' && (
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-500 text-white">
                    Active
                  </span>
                )}
              </div>
              <h4 className="font-bold text-sm text-white">Dark Mode (Default)</h4>
              <p className="text-xs text-slate-400 mt-1">
                Deep navy/charcoal background, blue/cyan accents, optimized for industrial monitoring control rooms.
              </p>
            </div>

            <div
              onClick={() => {
                if (theme !== 'light') toggleTheme();
              }}
              className={`p-5 rounded-2xl border-2 cursor-pointer transition-all ${
                theme === 'light'
                  ? 'border-blue-500 bg-white text-slate-900 shadow-lg shadow-blue-500/10'
                  : 'border-slate-200 dark:border-slate-800 bg-slate-100 text-slate-600 hover:border-slate-400'
              }`}
            >
              <div className="flex items-center justify-between mb-3">
                <div className="p-2 rounded-xl bg-amber-500/20 text-amber-600">
                  <Sun className="w-5 h-5" />
                </div>
                {theme === 'light' && (
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-600 text-white">
                    Active
                  </span>
                )}
              </div>
              <h4 className="font-bold text-sm text-slate-900">Light Mode</h4>
              <p className="text-xs text-slate-500 mt-1">
                Pure white card surfaces, slate borders, accessible contrast for high-ambient-light manufacturing floors.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* 4. SECURITY TAB */}
      {activeTab === 'security' && (
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm space-y-4 text-xs">
          <div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Security & API Authentication</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Token session configuration and API endpoint settings.
            </p>
          </div>

          <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-700/60 space-y-2">
            <div className="flex justify-between py-1">
              <span className="text-slate-400">Token Format:</span>
              <span className="font-mono text-slate-800 dark:text-slate-200">JSON Web Token (JWT) HS256</span>
            </div>
            <div className="flex justify-between py-1">
              <span className="text-slate-400">Authorization Scheme:</span>
              <span className="font-mono text-slate-800 dark:text-slate-200">Bearer &lt;token&gt;</span>
            </div>
            <div className="flex justify-between py-1">
              <span className="text-slate-400">API Base Prefix:</span>
              <span className="font-mono text-blue-500">/api/v1</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
