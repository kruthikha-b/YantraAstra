import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api/client';
import { RiskBadge } from '../components/RiskBadge';
import {
  AlertTriangle,
  Bell,
  CheckCircle2,
  Search,
  RefreshCw,
  Check,
  ChevronLeft,
  ChevronRight,
  Wrench,
  CheckCheck,
} from 'lucide-react';
import type { Alert, NotificationItem } from '../types';

export const AlertsPage: React.FC = () => {
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState<'alerts' | 'notifications'>('alerts');

  // Alerts State
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [alertsLoading, setAlertsLoading] = useState<boolean>(true);
  const [totalAlerts, setTotalAlerts] = useState<number>(0);
  const [alertsPage, setAlertsPage] = useState<number>(1);
  const [alertsPageSize] = useState<number>(10);

  // Notifications State (In-App only)
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [notifsLoading, setNotifsLoading] = useState<boolean>(true);
  const [totalNotifs, setTotalNotifs] = useState<number>(0);
  const [unreadCount, setUnreadCount] = useState<number>(0);

  // Filters
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [filterStatus, setFilterStatus] = useState<string>('ALL');
  const [filterSeverity, setFilterSeverity] = useState<string>('ALL');

  const fetchAlerts = async () => {
    setAlertsLoading(true);
    try {
      const statusVal = filterStatus !== 'ALL' ? filterStatus : undefined;
      const severityVal = filterSeverity !== 'ALL' ? filterSeverity : undefined;

      const res = await api.alerts.list({
        status: statusVal,
        severity: severityVal,
        page: alertsPage,
        page_size: alertsPageSize,
      });

      setAlerts(res.items || []);
      setTotalAlerts(res.total || 0);
    } catch (err) {
      console.warn('Failed to fetch alerts:', err);
    } finally {
      setAlertsLoading(false);
    }
  };

  const fetchNotifications = async () => {
    setNotifsLoading(true);
    try {
      const [res, unreadRes] = await Promise.all([
        api.notifications.list(1, 30),
        api.notifications.getUnreadCount(),
      ]);
      setNotifications(res.items || []);
      setTotalNotifs(res.total || 0);
      setUnreadCount(unreadRes.unread_count || 0);
    } catch (err) {
      console.warn('Failed to fetch notifications:', err);
    } finally {
      setNotifsLoading(false);
    }
  };

  useEffect(() => {
    fetchAlerts();
  }, [filterStatus, filterSeverity, alertsPage, alertsPageSize]);

  useEffect(() => {
    fetchNotifications();
  }, []);

  const handleAcknowledge = async (alertId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await api.alerts.acknowledge(alertId);
      fetchAlerts();
    } catch (err: any) {
      alert(`Could not acknowledge alert: ${err?.message}`);
    }
  };

  const handleResolve = async (alertId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await api.alerts.resolve(alertId);
      fetchAlerts();
    } catch (err: any) {
      alert(`Could not resolve alert: ${err?.message}`);
    }
  };

  const handleMarkNotifRead = async (notifId: number) => {
    try {
      await api.notifications.markAsRead(notifId);
      fetchNotifications();
    } catch (err) {
      console.warn('Failed to mark notification read:', err);
    }
  };

  const handleMarkAllNotifsRead = async () => {
    try {
      await api.notifications.markAllRead();
      fetchNotifications();
    } catch (err) {
      console.warn('Failed to mark all notifications read:', err);
    }
  };

  const filteredAlerts = alerts.filter((a) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return (
      (a.title && a.title.toLowerCase().includes(q)) ||
      (a.plain_summary && a.plain_summary.toLowerCase().includes(q)) ||
      a.message.toLowerCase().includes(q) ||
      (a.machine_name && a.machine_name.toLowerCase().includes(q)) ||
      (a.machine_id && a.machine_id.toLowerCase().includes(q))
    );
  });

  const totalAlertPages = Math.max(1, Math.ceil(totalAlerts / alertsPageSize));

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Alerts & In-App Notifications
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Clear machine risk incidents, recommended interventions, and your In-App notification feed
          </p>
        </div>

        <button
          onClick={() => {
            fetchAlerts();
            fetchNotifications();
          }}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs font-semibold transition-colors self-start md:self-auto"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh
        </button>
      </div>

      {/* Tabs */}
      <div className="border-b border-slate-200 dark:border-slate-800 flex items-center gap-2">
        <button
          onClick={() => setActiveTab('alerts')}
          className={`flex items-center gap-2 px-4 py-3 border-b-2 text-xs font-bold transition-all ${
            activeTab === 'alerts'
              ? 'border-blue-500 text-blue-600 dark:text-blue-400'
              : 'border-transparent text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          <AlertTriangle className="w-4 h-4 text-amber-500" />
          Machine Alerts ({totalAlerts})
        </button>

        <button
          onClick={() => setActiveTab('notifications')}
          className={`flex items-center gap-2 px-4 py-3 border-b-2 text-xs font-bold transition-all ${
            activeTab === 'notifications'
              ? 'border-blue-500 text-blue-600 dark:text-blue-400'
              : 'border-transparent text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          <Bell className="w-4 h-4 text-blue-500" />
          In-App Notification Feed ({totalNotifs})
          {unreadCount > 0 && (
            <span className="px-1.5 py-0.5 rounded-full text-[10px] font-bold bg-blue-600 text-white">
              {unreadCount} new
            </span>
          )}
        </button>
      </div>

      {/* TAB 1: ALERTS TABLE */}
      {activeTab === 'alerts' && (
        <div className="space-y-4">
          {/* Filter Bar */}
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex flex-wrap items-center gap-3">
            <div className="w-full sm:w-auto flex-1 min-w-[140px]">
              <select
                value={filterStatus}
                onChange={(e) => {
                  setFilterStatus(e.target.value);
                  setAlertsPage(1);
                }}
                className="w-full text-xs font-medium px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 focus:ring-2 focus:ring-blue-500"
              >
                <option value="ALL">All Statuses</option>
                <option value="ACTIVE">Active (Needs Action)</option>
                <option value="ACKNOWLEDGED">Acknowledged</option>
                <option value="RESOLVED">Resolved</option>
              </select>
            </div>

            <div className="w-full sm:w-auto flex-1 min-w-[140px]">
              <select
                value={filterSeverity}
                onChange={(e) => {
                  setFilterSeverity(e.target.value);
                  setAlertsPage(1);
                }}
                className="w-full text-xs font-medium px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 focus:ring-2 focus:ring-blue-500"
              >
                <option value="ALL">All Priorities</option>
                <option value="EMERGENCY">Emergency (Overdue)</option>
                <option value="CRITICAL">Critical</option>
                <option value="WARNING">Warning</option>
                <option value="INFO">Info</option>
              </select>
            </div>

            <div className="w-full md:w-72 relative">
              <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                placeholder="Search machine, issue, or action..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-9 pr-3 py-2 text-xs rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 placeholder-slate-400 focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          {/* Alerts Table */}
          <div className="rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm overflow-hidden">
            {alertsLoading ? (
              <div className="py-20 flex flex-col items-center justify-center gap-3">
                <RefreshCw className="w-8 h-8 text-blue-500 animate-spin" />
                <p className="text-sm text-slate-500 dark:text-slate-400">Loading machine alerts...</p>
              </div>
            ) : filteredAlerts.length === 0 ? (
              <div className="py-16 text-center">
                <CheckCircle2 className="w-12 h-12 text-emerald-500 mx-auto mb-3" />
                <h3 className="text-base font-bold text-slate-800 dark:text-slate-200">No Alerts Found</h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                  All monitored equipment is operating within safe thresholds or matches no active filter.
                </p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/40 text-slate-500 dark:text-slate-400 font-semibold tracking-wider uppercase">
                      <th className="py-3.5 px-4">Alert & Recommended Action</th>
                      <th className="py-3.5 px-4 whitespace-nowrap">Machine</th>
                      <th className="py-3.5 px-4 whitespace-nowrap">Priority</th>
                      <th className="py-3.5 px-4 whitespace-nowrap">Risk / Window</th>
                      <th className="py-3.5 px-4 whitespace-nowrap">Status</th>
                      <th className="py-3.5 px-4 whitespace-nowrap">Created</th>
                      <th className="py-3.5 px-4 text-right whitespace-nowrap">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
                    {filteredAlerts.map((a) => {
                      const isEmergency = a.severity === 'EMERGENCY' || a.alert_state === 'OVERDUE';
                      const isCritical = a.severity === 'CRITICAL';
                      const isWarning = a.severity === 'WARNING';
                      const isActive = a.status === 'ACTIVE' || a.status === 'OPEN';
                      const isAcked = a.status === 'ACKNOWLEDGED';

                      return (
                        <tr
                          key={a.id}
                          className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition-colors align-top"
                        >
                          {/* Alert Title, Plain Summary & Recommended Action */}
                          <td className="py-4 px-4 min-w-[260px] max-w-md">
                            <div className="flex items-start gap-3">
                              <div
                                className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 mt-0.5 ${
                                  isEmergency || isCritical
                                    ? 'bg-red-500/10 text-red-500 border border-red-500/20'
                                    : isWarning
                                    ? 'bg-amber-500/10 text-amber-500 border border-amber-500/20'
                                    : 'bg-blue-500/10 text-blue-500 border border-blue-500/20'
                                }`}
                              >
                                <AlertTriangle className="w-4 h-4" />
                              </div>
                              <div className="space-y-1">
                                <div className="font-bold text-slate-900 dark:text-white">
                                  {a.title || 'Equipment Risk Alert'}
                                </div>
                                <p className="text-[11px] text-slate-600 dark:text-slate-300 leading-relaxed">
                                  {a.plain_summary || a.message}
                                </p>
                                {a.recommended_action && (
                                  <p className="text-[11px] text-blue-600 dark:text-blue-400 font-medium leading-snug">
                                    Action: {a.recommended_action}
                                  </p>
                                )}
                              </div>
                            </div>
                          </td>

                          {/* Machine */}
                          <td className="py-4 px-4 whitespace-nowrap">
                            <button
                              onClick={() => navigate(`/machines/${a.machine_id}`)}
                              className="text-left group"
                            >
                              <span className="font-semibold text-slate-900 dark:text-white group-hover:text-blue-500 block">
                                {a.machine_name || a.machine?.name || a.machine_id}
                              </span>
                              <span className="text-[11px] font-mono text-slate-400 block">
                                {a.machine_id}
                              </span>
                              {a.machine_type_name && (
                                <span className="text-[10px] text-slate-400 block">
                                  {a.machine_type_name}
                                </span>
                              )}
                            </button>
                          </td>

                          {/* Priority & Risk Badge */}
                          <td className="py-4 px-4 whitespace-nowrap">
                            <div className="flex flex-col items-start gap-1">
                              <RiskBadge state={a.alert_state} size="sm" />
                              <span
                                className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold ${
                                  isEmergency
                                    ? 'bg-red-600/20 text-red-500'
                                    : isCritical
                                    ? 'bg-rose-500/15 text-rose-500'
                                    : isWarning
                                    ? 'bg-amber-500/15 text-amber-500'
                                    : 'bg-blue-500/15 text-blue-500'
                                }`}
                              >
                                {a.severity}
                              </span>
                            </div>
                          </td>

                          {/* Risk % / Window */}
                          <td className="py-4 px-4 whitespace-nowrap font-mono">
                            <div className="space-y-0.5">
                              {a.calibrated_risk != null && (
                                <div className="font-bold text-slate-900 dark:text-white">
                                  {(a.calibrated_risk * 100).toFixed(1)}% risk
                                </div>
                              )}
                              {a.safe_window_remaining != null && a.unit && (
                                <div className="text-[11px] text-amber-600 dark:text-amber-400">
                                  Window: {a.safe_window_remaining.toFixed(1)} {a.unit}
                                </div>
                              )}
                              {a.calibrated_risk == null && a.safe_window_remaining == null && (
                                <span className="text-slate-400">—</span>
                              )}
                            </div>
                          </td>

                          {/* Status */}
                          <td className="py-4 px-4 whitespace-nowrap">
                            <span
                              className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[10px] font-bold ${
                                isActive
                                  ? 'bg-rose-500/15 text-rose-600 dark:text-rose-400'
                                  : isAcked
                                  ? 'bg-amber-500/15 text-amber-600 dark:text-amber-400'
                                  : 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400'
                              }`}
                            >
                              {isActive ? 'Active' : isAcked ? 'Acknowledged' : 'Resolved'}
                            </span>
                          </td>

                          {/* Created Time */}
                          <td className="py-4 px-4 text-slate-500 dark:text-slate-400 text-[11px] whitespace-nowrap">
                            {new Date(a.created_at).toLocaleString([], {
                              month: 'short',
                              day: 'numeric',
                              hour: '2-digit',
                              minute: '2-digit',
                            })}
                          </td>

                          {/* Actions */}
                          <td className="py-4 px-4 text-right whitespace-nowrap">
                            <div className="inline-flex items-center gap-1.5">
                              {a.machine_id && (
                                <button
                                  onClick={() => navigate(`/machines/${a.machine_id}`)}
                                  className="px-2.5 py-1 rounded-lg text-[11px] font-semibold text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-900/20 transition-colors"
                                >
                                  Inspect
                                </button>
                              )}

                              {isActive && (
                                <button
                                  onClick={(e) => handleAcknowledge(a.id, e)}
                                  className="px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-amber-500/10 text-amber-600 dark:text-amber-400 hover:bg-amber-500/20 transition-colors"
                                >
                                  Acknowledge
                                </button>
                              )}

                              {(isActive || isAcked) && (
                                <button
                                  onClick={(e) => handleResolve(a.id, e)}
                                  className="px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 hover:bg-emerald-500/20 transition-colors"
                                >
                                  Resolve
                                </button>
                              )}
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}

            {/* Pagination */}
            <div className="p-4 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
              <div>
                Showing <span className="font-semibold text-slate-700 dark:text-slate-200">{filteredAlerts.length}</span> of{' '}
                <span className="font-semibold text-slate-700 dark:text-slate-200">{totalAlerts}</span> alerts
              </div>

              <div className="flex items-center gap-2">
                <button
                  disabled={alertsPage <= 1}
                  onClick={() => setAlertsPage((p) => Math.max(1, p - 1))}
                  className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 disabled:opacity-40"
                >
                  <ChevronLeft className="w-3.5 h-3.5" />
                </button>
                <span className="font-semibold">{alertsPage} / {totalAlertPages}</span>
                <button
                  disabled={alertsPage >= totalAlertPages}
                  onClick={() => setAlertsPage((p) => Math.min(totalAlertPages, p + 1))}
                  className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 disabled:opacity-40"
                >
                  <ChevronRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: IN-APP NOTIFICATION FEED */}
      {activeTab === 'notifications' && (
        <div className="space-y-4">
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-emerald-500/10 text-emerald-500 flex items-center justify-center shrink-0">
                <Bell className="w-4 h-4" />
              </div>
              <div>
                <span className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  In-App Notifications Active
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 text-emerald-500">
                    Real-Time Feed
                  </span>
                </span>
                <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                  All machine risk alerts, escalations, and recovery notices appear directly in this In-App feed and the header bell.
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              {unreadCount > 0 && (
                <button
                  onClick={handleMarkAllNotifsRead}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold text-xs shadow-sm transition-colors cursor-pointer"
                >
                  <CheckCheck className="w-3.5 h-3.5" />
                  Mark All Read ({unreadCount})
                </button>
              )}
              <button
                onClick={() => navigate('/settings')}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 font-semibold text-xs transition-colors cursor-pointer"
              >
                <Wrench className="w-3.5 h-3.5" />
                Notification Preferences
              </button>
            </div>
          </div>

          <div className="rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm overflow-hidden">
            {notifsLoading ? (
              <div className="py-20 flex flex-col items-center justify-center gap-3">
                <RefreshCw className="w-8 h-8 text-blue-500 animate-spin" />
                <p className="text-sm text-slate-500 dark:text-slate-400">Loading In-App notifications...</p>
              </div>
            ) : notifications.length === 0 ? (
              <div className="py-16 text-center text-xs text-slate-500 dark:text-slate-400">
                No In-App notifications recorded yet. Notifications appear automatically when machine risk changes.
              </div>
            ) : (
              <div className="divide-y divide-slate-100 dark:divide-slate-800/60">
                {notifications.map((n) => (
                  <div
                    key={n.id}
                    className={`p-4 flex items-start justify-between gap-4 transition-colors text-xs ${
                      !n.is_read
                        ? 'bg-blue-50/40 dark:bg-blue-950/20 hover:bg-blue-50/70 dark:hover:bg-blue-950/30'
                        : 'hover:bg-slate-50 dark:hover:bg-slate-800/40'
                    }`}
                  >
                    <div className="flex items-start gap-3">
                      <div className="p-2 rounded-xl bg-blue-500/10 text-blue-500 shrink-0 mt-0.5">
                        <Bell className="w-4 h-4" />
                      </div>
                      <div className="space-y-1">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300">
                            IN-APP
                          </span>
                          {n.event_type && (
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                              {n.event_type.replace(/_/g, ' ')}
                            </span>
                          )}
                          {!n.is_read && (
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-600 text-white">
                              Unread
                            </span>
                          )}
                        </div>
                        <p className="text-slate-800 dark:text-slate-200 leading-relaxed font-medium">
                          {n.message}
                        </p>
                      </div>
                    </div>

                    <div className="flex flex-col items-end gap-1.5 shrink-0">
                      <span className="text-[11px] text-slate-400 whitespace-nowrap">
                        {new Date(n.created_at).toLocaleString([], {
                          month: 'short',
                          day: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit',
                        })}
                      </span>
                      {!n.is_read && (
                        <button
                          onClick={() => handleMarkNotifRead(n.id)}
                          className="inline-flex items-center gap-1 text-[11px] font-semibold text-blue-600 dark:text-blue-400 hover:underline"
                        >
                          <Check className="w-3 h-3" />
                          Mark read
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
