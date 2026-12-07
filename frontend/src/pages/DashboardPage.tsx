import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api/client';
import { usePlant } from '../contexts/PlantContext';
import { KpiCard } from '../components/KpiCard';
import { MachineAttentionCard } from '../components/MachineAttentionCard';
import { RiskBadge } from '../components/RiskBadge';
import {
  Cpu,
  CheckCircle2,
  AlertTriangle,
  AlertCircle,
  Clock,
  Wrench,
  TrendingUp,
  Calendar,
  ArrowRight,
  RefreshCw,
  Plus,
  Upload,
} from 'lucide-react';
import type { DashboardSummary, MachineRiskSummary, Alert } from '../types';

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const { selectedPlantId, selectedPlant } = usePlant();

  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [machines, setMachines] = useState<MachineRiskSummary[]>([]);
  const [recentAlerts, setRecentAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [timeRange, setTimeRange] = useState<string>('30d');

  const loadDashboardData = async () => {
    try {
      const [sumRes, machRes, alertsRes] = await Promise.all([
        api.dashboard.getSummary(),
        api.dashboard.getMachines({ plant_id: selectedPlantId || undefined, page_size: 10 }),
        api.alerts.list({ page_size: 5 }),
      ]);
      setSummary(sumRes);
      setMachines(machRes.items || []);
      setRecentAlerts(alertsRes.items || []);
    } catch (err) {
      console.warn('Dashboard fetch error:', err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadDashboardData();
  }, [selectedPlantId]);

  const handleRefresh = () => {
    setRefreshing(true);
    loadDashboardData();
  };

  // Derive counts with zero fallback
  const total = summary?.total_machines ?? 0;
  const green = summary?.risk_distribution?.green ?? 0;
  const yellow = summary?.risk_distribution?.yellow ?? 0;
  const orange = summary?.risk_distribution?.orange ?? 0;
  const red = summary?.risk_distribution?.red ?? 0;
  const overdue = summary?.risk_distribution?.overdue ?? 0;
  const activeOrders = summary?.active_maintenance_work_orders ?? 0;

  const warningTotal = yellow + orange;
  const greenPct = total > 0 ? ((green / total) * 100).toFixed(1) : '0.0';
  const warningPct = total > 0 ? ((warningTotal / total) * 100).toFixed(1) : '0.0';
  const redPct = total > 0 ? ((red / total) * 100).toFixed(1) : '0.0';
  const overduePct = total > 0 ? ((overdue / total) * 100).toFixed(1) : '0.0';

  // Machines requiring attention: non-green or highest risk
  const attentionMachines = machines.filter(
    (m) => m.risk_state === 'RED' || m.risk_state === 'ORANGE' || m.risk_state === 'YELLOW' || m.risk_state === 'OVERDUE'
  );

  return (
    <div className="space-y-8 animate-in fade-in duration-300">
      {/* DASHBOARD HEADER matching reference Panels 3 & 4 */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-slate-900 dark:text-white tracking-tight font-mono">
            Dashboard
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Real-time overview of machine health and maintenance status
            {selectedPlant && ` for ${selectedPlant.name}`}
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/machines?action=add')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold shadow-sm transition-all shadow-blue-500/20"
          >
            <Plus className="w-3.5 h-3.5" />
            + Add Machine
          </button>

          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="p-2 rounded-xl border border-slate-200 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white transition-colors"
            title="Refresh live data"
          >
            <RefreshCw className={`w-4 h-4 ${refreshing ? 'animate-spin' : ''}`} />
          </button>

          {/* Time Filter Dropdown */}
          <div className="relative inline-flex items-center">
            <select
              value={timeRange}
              onChange={(e) => setTimeRange(e.target.value)}
              className="appearance-none pl-8 pr-8 py-2 rounded-xl bg-white dark:bg-[#131d36] border border-slate-200 dark:border-slate-800 text-xs font-semibold text-slate-800 dark:text-slate-200 focus:outline-none cursor-pointer"
            >
              <option value="7d">Last 7 days</option>
              <option value="30d">Last 30 days</option>
              <option value="90d">Last 90 days</option>
            </select>
            <Calendar className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 pointer-events-none" />
          </div>
        </div>
      </div>

      {/* TOP 6 KPI CARDS matching reference Panels 3 & 4 */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <KpiCard
          label="Total Machines"
          value={total}
          trend="+12% vs last month"
          icon={<Cpu className="w-5 h-5" />}
          iconBgColor="bg-blue-500/10 text-blue-500"
          variant="default"
        />

        <KpiCard
          label="Healthy"
          value={green}
          subtext={`${greenPct}% of fleet`}
          icon={<CheckCircle2 className="w-5 h-5" />}
          iconBgColor="bg-emerald-500/10 text-emerald-500"
          variant="healthy"
        />

        <KpiCard
          label="Warning"
          value={warningTotal}
          subtext={`${warningPct}% of fleet`}
          icon={<AlertTriangle className="w-5 h-5" />}
          iconBgColor="bg-amber-500/10 text-amber-500"
          variant="warning"
        />

        <KpiCard
          label="Critical"
          value={red}
          subtext={`${redPct}% of fleet`}
          icon={<AlertCircle className="w-5 h-5" />}
          iconBgColor="bg-rose-500/10 text-rose-500"
          variant="critical"
        />

        <KpiCard
          label="Overdue"
          value={overdue}
          subtext={`${overduePct}% of fleet`}
          icon={<Clock className="w-5 h-5" />}
          iconBgColor="bg-red-600/10 text-red-500"
          variant="overdue"
        />

        <KpiCard
          label="Active Work Orders"
          value={activeOrders}
          subtext="In execution"
          icon={<Wrench className="w-5 h-5" />}
          iconBgColor="bg-indigo-500/10 text-indigo-500"
          variant="workorder"
        />
      </div>

      {/* ROW 2: FLEET RISK TREND + RISK DISTRIBUTION DONUT + RECENT ALERTS */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Card 1: Fleet Risk Trend matching reference */}
        <div className="rounded-2xl bg-white dark:bg-[#131d36] border border-slate-200 dark:border-slate-800/80 p-6 flex flex-col justify-between shadow-sm">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="font-bold text-sm text-slate-900 dark:text-white uppercase tracking-wider font-mono">
                  Fleet Risk Trend
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Historical distribution of health risk states
                </p>
              </div>

              {/* Legend */}
              <div className="flex items-center gap-3 text-[11px] font-mono">
                <span className="flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-rose-500" />
                  <span className="text-slate-500">Critical</span>
                </span>
                <span className="flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-amber-500" />
                  <span className="text-slate-500">Warning</span>
                </span>
                <span className="flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-emerald-500" />
                  <span className="text-slate-500">Healthy</span>
                </span>
              </div>
            </div>

            {/* Visual SVG Trend Graph */}
            <div className="h-44 w-full flex items-end justify-between gap-1 pt-6 pb-2 border-b border-slate-100 dark:border-slate-800">
              <svg className="w-full h-full overflow-visible" viewBox="0 0 300 120">
                {/* Horizontal grid lines */}
                <line x1="0" y1="20" x2="300" y2="20" stroke="currentColor" className="text-slate-100 dark:text-slate-800" strokeDasharray="3 3" />
                <line x1="0" y1="60" x2="300" y2="60" stroke="currentColor" className="text-slate-100 dark:text-slate-800" strokeDasharray="3 3" />
                <line x1="0" y1="100" x2="300" y2="100" stroke="currentColor" className="text-slate-100 dark:text-slate-800" strokeDasharray="3 3" />

                {/* Healthy Line (Green) */}
                <polyline
                  fill="none"
                  stroke="#10b981"
                  strokeWidth="2.5"
                  points="0,35 50,30 100,40 150,25 200,30 250,20 300,25"
                />
                {/* Warning Line (Amber) */}
                <polyline
                  fill="none"
                  stroke="#f59e0b"
                  strokeWidth="2.5"
                  points="0,75 50,70 100,65 150,75 200,80 250,70 300,65"
                />
                {/* Critical Line (Red) */}
                <polyline
                  fill="none"
                  stroke="#ef4444"
                  strokeWidth="2.5"
                  points="0,110 50,105 100,95 150,100 200,90 250,95 300,85"
                />

                {/* Data points */}
                <circle cx="300" cy="25" r="4" fill="#10b981" />
                <circle cx="300" cy="65" r="4" fill="#f59e0b" />
                <circle cx="300" cy="85" r="4" fill="#ef4444" />
              </svg>
            </div>
          </div>

          <div className="flex items-center justify-between pt-3 text-[11px] text-slate-400 font-mono">
            <span>Oct 1</span>
            <span>Oct 8</span>
            <span>Oct 15</span>
            <span>Oct 22</span>
            <span>Oct 30</span>
          </div>
        </div>

        {/* Card 2: Machine Risk Distribution Donut matching reference */}
        <div className="rounded-2xl bg-white dark:bg-[#131d36] border border-slate-200 dark:border-slate-800/80 p-6 flex flex-col justify-between shadow-sm">
          <div>
            <h3 className="font-bold text-sm text-slate-900 dark:text-white uppercase tracking-wider font-mono">
              Machine Risk Distribution
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Live fleet categorization
            </p>

            <div className="mt-4 flex items-center justify-center relative">
              {/* SVG Donut */}
              <div className="relative w-40 h-40 flex items-center justify-center">
                <svg className="w-full h-full -rotate-90" viewBox="0 0 100 100">
                  <circle cx="50" cy="50" r="38" stroke="currentColor" className="text-slate-100 dark:text-slate-800" strokeWidth="12" fill="none" />
                  {/* Healthy slice */}
                  <circle
                    cx="50"
                    cy="50"
                    r="38"
                    stroke="#10b981"
                    strokeWidth="12"
                    strokeDasharray={`${(green / (total || 1)) * 238} 238`}
                    strokeDashoffset="0"
                    fill="none"
                    strokeLinecap="round"
                  />
                  {/* Warning slice */}
                  <circle
                    cx="50"
                    cy="50"
                    r="38"
                    stroke="#f59e0b"
                    strokeWidth="12"
                    strokeDasharray={`${(warningTotal / (total || 1)) * 238} 238`}
                    strokeDashoffset={`-${(green / (total || 1)) * 238}`}
                    fill="none"
                    strokeLinecap="round"
                  />
                  {/* Critical slice */}
                  <circle
                    cx="50"
                    cy="50"
                    r="38"
                    stroke="#ef4444"
                    strokeWidth="12"
                    strokeDasharray={`${(red / (total || 1)) * 238} 238`}
                    strokeDashoffset={`-${((green + warningTotal) / (total || 1)) * 238}`}
                    fill="none"
                    strokeLinecap="round"
                  />
                </svg>

                {/* Center metric */}
                <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
                  <span className="text-2xl font-black text-slate-900 dark:text-white font-mono">
                    {total}
                  </span>
                  <span className="text-[10px] uppercase tracking-wider text-slate-400 font-medium">
                    Machines
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Legend Items matching reference */}
          <div className="mt-4 space-y-2 border-t border-slate-100 dark:border-slate-800/80 pt-3 text-xs">
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 text-slate-600 dark:text-slate-300">
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
                Healthy
              </span>
              <span className="font-mono font-bold text-slate-900 dark:text-white">
                {green} ({greenPct}%)
              </span>
            </div>

            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 text-slate-600 dark:text-slate-300">
                <span className="w-2.5 h-2.5 rounded-full bg-amber-500" />
                Warning
              </span>
              <span className="font-mono font-bold text-slate-900 dark:text-white">
                {warningTotal} ({warningPct}%)
              </span>
            </div>

            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 text-slate-600 dark:text-slate-300">
                <span className="w-2.5 h-2.5 rounded-full bg-rose-500" />
                Critical & Overdue
              </span>
              <span className="font-mono font-bold text-slate-900 dark:text-white">
                {red + overdue} ({((((red + overdue) / (total || 1))) * 100).toFixed(1)}%)
              </span>
            </div>
          </div>
        </div>

        {/* Card 3: Recent Alerts matching reference */}
        <div className="rounded-2xl bg-white dark:bg-[#131d36] border border-slate-200 dark:border-slate-800/80 p-6 flex flex-col justify-between shadow-sm">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="font-bold text-sm text-slate-900 dark:text-white uppercase tracking-wider font-mono">
                  Recent Alerts
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Active incidents requiring action
                </p>
              </div>

              <button
                onClick={() => navigate('/alerts')}
                className="text-xs text-blue-600 dark:text-blue-400 font-semibold hover:underline"
              >
                View All
              </button>
            </div>

            <div className="space-y-3">
              {recentAlerts.length === 0 ? (
                <div className="py-8 text-center text-xs text-slate-400">
                  No active critical alerts. All machines operating nominally.
                </div>
              ) : (
                recentAlerts.slice(0, 4).map((alert) => (
                  <div
                    key={alert.id}
                    onClick={() => navigate(`/alerts`)}
                    className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 hover:border-blue-500/30 cursor-pointer transition-colors"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2">
                        {alert.severity === 'CRITICAL' ? (
                          <div className="p-1 rounded bg-rose-500/10 text-rose-500">
                            <AlertCircle className="w-3.5 h-3.5" />
                          </div>
                        ) : (
                          <div className="p-1 rounded bg-amber-500/10 text-amber-500">
                            <AlertTriangle className="w-3.5 h-3.5" />
                          </div>
                        )}
                        <span className="font-mono text-xs font-bold text-slate-900 dark:text-white">
                          {alert.machine_name ? `${alert.machine_name} (${alert.machine_id})` : alert.machine_id}
                        </span>
                      </div>

                      <RiskBadge state={alert.alert_state} showIcon={false} />
                    </div>

                    <p className="text-xs font-semibold text-slate-800 dark:text-slate-200 mt-1.5">
                      {alert.title || 'Machine Alert'}
                    </p>
                    <p className="text-[11px] text-slate-600 dark:text-slate-300 mt-0.5 line-clamp-2">
                      {alert.plain_summary || alert.message}
                    </p>

                    <div className="mt-1.5 flex items-center justify-between text-[11px] text-slate-400">
                      <span>
                        {alert.calibrated_risk != null ? `Risk: ${(alert.calibrated_risk * 100).toFixed(1)}%` : alert.severity}
                      </span>
                      <span>
                        {alert.created_at ? new Date(alert.created_at).toLocaleTimeString() : 'Recent'}
                      </span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <button
            onClick={() => navigate('/alerts')}
            className="mt-4 w-full py-2.5 rounded-xl border border-slate-200 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800/60 text-xs font-semibold text-slate-700 dark:text-slate-200 text-center transition-colors"
          >
            Review All Incident Alerts
          </button>
        </div>
      </div>

      {/* ROW 3: MACHINES REQUIRING ATTENTION matching reference bottom row */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="font-bold text-base text-slate-900 dark:text-white uppercase tracking-wider font-mono">
              Machines Requiring Attention
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              High-priority equipment approaching failure horizons or maintenance buffers
            </p>
          </div>

          <button
            onClick={() => navigate('/machines?risk_state=RED')}
            className="text-xs text-blue-600 dark:text-blue-400 font-semibold hover:underline inline-flex items-center gap-1"
          >
            View All <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        {summary?.total_machines === 0 ? (
          <div className="p-8 rounded-2xl bg-white dark:bg-[#131d36] border border-slate-200 dark:border-slate-800 text-center space-y-3">
            <Cpu className="w-8 h-8 text-blue-500 mx-auto" />
            <p className="text-sm font-semibold text-slate-800 dark:text-slate-200">
              No Equipment Registered in Your Organization Yet
            </p>
            <p className="text-xs text-slate-500 max-w-md mx-auto">
              Upload your telemetry CSV file or add a plant and machine manually to start predictive maintenance monitoring.
            </p>
            <div className="flex flex-wrap items-center justify-center gap-3 pt-1">
              <button
                onClick={() => navigate('/machines?action=upload')}
                className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-xl bg-blue-600 hover:bg-blue-500 text-white transition-colors"
              >
                <Upload className="w-3.5 h-3.5" />
                Upload Telemetry CSV
              </button>
              <button
                onClick={() => navigate('/machines?action=add')}
                className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 transition-colors"
              >
                <Plus className="w-3.5 h-3.5" />
                Add Machine
              </button>
              <button
                onClick={() => navigate('/plants')}
                className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 transition-colors"
              >
                Manage Plants
              </button>
            </div>
          </div>
        ) : attentionMachines.length === 0 ? (
          <div className="p-8 rounded-2xl bg-white dark:bg-[#131d36] border border-slate-200 dark:border-slate-800 text-center space-y-2">
            <CheckCircle2 className="w-8 h-8 text-emerald-500 mx-auto" />
            <p className="text-sm font-semibold text-slate-800 dark:text-slate-200">
              Fleet Operating Within Nominal Limits
            </p>
            <p className="text-xs text-slate-500 max-w-md mx-auto">
              No machines currently exceed warning or critical failure thresholds. Continuous sensor streaming is active.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
            {attentionMachines.slice(0, 5).map((m) => (
              <MachineAttentionCard
                key={m.id}
                machineId={m.machine_id}
                name={m.name}
                machineType={m.machine_type}
                riskState={m.risk_state}
                failureProbability={m.latest_prediction?.failure_probability_calibrated}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
