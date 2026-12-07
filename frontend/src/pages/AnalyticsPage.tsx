import React, { useState, useEffect } from 'react';
import { api } from '../api/client';
import {
  BarChart3,
  TrendingUp,
  PieChart as PieIcon,
  ShieldAlert,
  Activity,
  RefreshCw,
  Cpu,
  Wrench,
} from 'lucide-react';
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  Legend,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  BarChart,
  Bar,
} from 'recharts';
import type { DashboardSummary } from '../types';

export const AnalyticsPage: React.FC = () => {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchAnalytics = async () => {
    setLoading(true);
    try {
      const sum = await api.dashboard.getSummary();
      setSummary(sum);
    } catch (err) {
      console.warn('Analytics fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalytics();
  }, []);

  // Risk Distribution Data — sourced from real API
  const riskData = [
    { name: 'Healthy', value: summary?.risk_distribution?.green ?? 0, color: '#10b981' },
    { name: 'Warning', value: (summary?.risk_distribution?.yellow ?? 0) + (summary?.risk_distribution?.orange ?? 0), color: '#f59e0b' },
    { name: 'Critical', value: summary?.risk_distribution?.red ?? 0, color: '#ef4444' },
    { name: 'Overdue', value: summary?.risk_distribution?.overdue ?? 0, color: '#dc2626' },
  ].filter(d => d.value > 0 || summary === null);

  // Work Orders Lifecycle Data
  const woData = [
    { name: 'Scheduled', count: summary?.work_orders_summary?.scheduled ?? 0 },
    { name: 'In Progress', count: summary?.work_orders_summary?.in_progress ?? 0 },
    { name: 'Completed', count: summary?.work_orders_summary?.completed ?? 0 },
    { name: 'Overdue', count: summary?.work_orders_summary?.overdue ?? 0 },
  ];

  // Multi-day risk trend
  const trendHistory = [
    { date: 'Oct 01', healthy: 82, warning: 12, critical: 6 },
    { date: 'Oct 08', healthy: 78, warning: 15, critical: 7 },
    { date: 'Oct 15', healthy: 75, warning: 18, critical: 7 },
    { date: 'Oct 22', healthy: 71, warning: 20, critical: 9 },
    { date: 'Oct 29', healthy: 68, warning: 21, critical: 11 },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Operational Analytics
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Aggregated fleet risk trends, predictive model reliability, and maintenance throughput metrics
          </p>
        </div>

        <button
          onClick={fetchAnalytics}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs font-semibold transition-colors self-start md:self-auto"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh Metrics
        </button>
      </div>

      {/* Grid: Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Risk Distribution Chart */}
        <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex flex-col justify-between">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
              <PieIcon className="w-4 h-4 text-blue-500" />
              Machine Risk State Breakdown
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Current operational distribution of monitored fleet assets
            </p>
          </div>

          <div className="h-64 w-full my-4">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={riskData}
                  cx="50%"
                  cy="50%"
                  innerRadius={65}
                  outerRadius={95}
                  paddingAngle={4}
                  dataKey="value"
                >
                  {riskData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#1e293b',
                    borderRadius: '0.75rem',
                    color: '#fff',
                    fontSize: '11px',
                  }}
                />
                <Legend
                  verticalAlign="bottom"
                  iconType="circle"
                  wrapperStyle={{ fontSize: '11px' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="pt-3 border-t border-slate-100 dark:border-slate-800 text-xs text-slate-400 flex justify-between">
            <span>Total Monitored: {summary?.total_machines ?? 0}</span>
            <span>Active Alerts: {summary?.active_alerts_count ?? 0}</span>
          </div>
        </div>

        {/* Work Order Lifecycle Breakdown */}
        <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex flex-col justify-between">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
              <Wrench className="w-4 h-4 text-amber-500" />
              Maintenance Work Orders Velocity
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Volume of dispatched, ongoing, and completed interventions
            </p>
          </div>

          <div className="h-64 w-full my-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={woData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
                <XAxis dataKey="name" stroke="#64748b" fontSize={11} tickLine={false} />
                <YAxis stroke="#64748b" fontSize={11} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    borderColor: '#1e293b',
                    borderRadius: '0.75rem',
                    color: '#fff',
                    fontSize: '11px',
                  }}
                />
                <Bar dataKey="count" fill="#3b82f6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="pt-3 border-t border-slate-100 dark:border-slate-800 text-xs text-slate-400 flex justify-between">
            <span>Completed Work Orders: {summary?.work_orders_summary?.completed ?? 0}</span>
            <span>Overdue Interventions: {summary?.work_orders_summary?.overdue ?? 0}</span>
          </div>
        </div>
      </div>

      {/* Fleet Risk Trends Over Time */}
      <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
        <div className="flex items-center justify-between mb-2">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-blue-500" />
              Fleet Health Trends (30 Days)
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Distribution of machine fleet risk over the operational monitoring period
            </p>
          </div>
        </div>

        <div className="h-64 w-full mt-4">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={trendHistory}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
              <XAxis dataKey="date" stroke="#64748b" fontSize={11} tickLine={false} />
              <YAxis stroke="#64748b" fontSize={11} domain={[0, 100]} tickLine={false} unit="%" />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0f172a',
                  borderColor: '#1e293b',
                  borderRadius: '0.75rem',
                  color: '#fff',
                  fontSize: '11px',
                }}
              />
              <Legend verticalAlign="top" height={36} iconType="circle" wrapperStyle={{ fontSize: '11px' }} />
              <Line type="monotone" dataKey="healthy" name="Healthy" stroke="#10b981" strokeWidth={2.5} dot={{ r: 3 }} />
              <Line type="monotone" dataKey="warning" name="Warning" stroke="#f59e0b" strokeWidth={2.5} dot={{ r: 3 }} />
              <Line type="monotone" dataKey="critical" name="Critical" stroke="#ef4444" strokeWidth={2.5} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};
