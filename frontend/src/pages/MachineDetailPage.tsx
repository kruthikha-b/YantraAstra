import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { api } from '../api/client';
import { StatusBadge } from '../components/StatusBadge';
import { RiskBadge } from '../components/RiskBadge';
import { SHAPBarChart } from '../components/SHAPBarChart';
import { AdaptiveTimeline } from '../components/AdaptiveTimeline';
import {
  Cpu,
  ArrowLeft,
  Activity,
  BarChart3,
  Sparkles,
  Wrench,
  Clock,
  Settings,
  TrendingUp,
  RefreshCw,
  Play,
  ShieldAlert,
  X,
  FileDown,
  AlertTriangle,
  CheckCircle2,
  ShieldCheck,
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import type {
  Machine,
  Prediction,
  TelemetryRecord,
  MaintenanceWorkOrder,
  DeadlineRevision,
} from '../types';

export const MachineDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [machine, setMachine] = useState<Machine | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<
    'overview' | 'telemetry' | 'predictions' | 'shap' | 'maintenance' | 'history' | 'config'
  >('overview');

  // Sub-data states
  const [telemetry, setTelemetry] = useState<TelemetryRecord[]>([]);
  const [predictions, setPredictions] = useState<Prediction[]>([]);
  const [workOrders, setWorkOrders] = useState<MaintenanceWorkOrder[]>([]);
  const [deadlines, setDeadlines] = useState<DeadlineRevision[]>([]);
  const [config, setConfig] = useState<any>(null);

  // Modals
  const [showPredictModal, setShowPredictModal] = useState<boolean>(false);
  const [showWorkOrderModal, setShowWorkOrderModal] = useState<boolean>(false);
  const [predictLoading, setPredictLoading] = useState<boolean>(false);
  const [predictResult, setPredictResult] = useState<Prediction | null>(null);
  const [pdfDownloading, setPdfDownloading] = useState<boolean>(false);

  const handleDownloadPdf = async (predictionId?: number) => {
    if (!id) return;
    setPdfDownloading(true);
    try {
      await api.machines.downloadPdfReport(id, predictionId);
    } catch (err: any) {
      alert(err?.message || 'Failed to download PDF report.');
    } finally {
      setPdfDownloading(false);
    }
  };

  // Work order form
  const [woForm, setWoForm] = useState({
    title: '',
    description: '',
    technician: '',
    notes: '',
  });
  const [woSubmitting, setWoSubmitting] = useState(false);

  // Domain-specific prediction payload forms
  const [predictError, setPredictError] = useState<string | null>(null);

  const [ai4iForm, setAi4iForm] = useState({
    productId: 'L47180',
    type: 'L',
    airTemperature: '298.2',
    processTemperature: '308.7',
    rotationalSpeed: '1503',
    torque: '42.8',
    toolWear: '15',
  });

  const [pronostiaForm, setPronostiaForm] = useState({
    productId: 'BEARING-EXP-1-3',
    ch_h_rms: '0.85',
    ch_h_peak: '2.45',
    ch_v_rms: '0.75',
    ch_v_peak: '2.20',
    ch_h_kurtosis: '3.20',
    horizonValue: '14.5',
  });

  const [cncForm, setCncForm] = useState({
    productId: 'CNC-CYCLE-450',
    spindleCurrent: '24.5',
    adoc: '1.5',
    rdoc: '0.8',
    horizonValue: '42',
  });

  // Fetch machine and primary data
  const loadMachineData = async () => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.machines.get(id);
      setMachine(res.machine);

      // Fetch related records in parallel
      const resolvedType = (res.machine?.machine_type_name || res.machine?.machine_type?.name || '').toUpperCase();
      const resolvedId = (res.machine?.machine_id || '').toUpperCase();
      const unitForConfig = resolvedType.includes('CNC') || resolvedId.includes('CNC') ? 'cycles' : 'hours';

      const [telemRes, predRes, woRes, deadRes, confRes] = await Promise.allSettled([
        api.telemetry.getMachineTelemetry(id, 1, 25),
        api.predictions.getMachinePredictions(id, 1, 10),
        api.maintenance.list({ machine_id: id, page_size: 20 }),
        api.machines.getDeadlines(id, 1, 15),
        api.machines.getConfig(id, unitForConfig),
      ]);

      if (telemRes.status === 'fulfilled') setTelemetry(telemRes.value.items || []);
      if (predRes.status === 'fulfilled') setPredictions(predRes.value.items || []);
      if (woRes.status === 'fulfilled') setWorkOrders(woRes.value.items || []);
      if (deadRes.status === 'fulfilled') setDeadlines(deadRes.value.items || []);
      if (confRes.status === 'fulfilled') setConfig(confRes.value.effective_config || null);
    } catch (err: any) {
      setError(err?.message || 'Failed to load machine asset details.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMachineData();
  }, [id]);

  // Run Domain-Aware Real Prediction
  const handleRunPrediction = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!id || !machine) return;
    setPredictLoading(true);
    setPredictError(null);

    const mType = (machine.machine_type_name || machine.machine_type?.name || '').toUpperCase();
    const mId = machine.machine_id.toUpperCase();
    const isPronostia = mType.includes('PRON') || mId.includes('PRON') || mType.includes('BEARING');
    const isCnc = mType.includes('CNC') || mId.includes('CNC');

    let payload: Record<string, any>;

    if (isPronostia) {
      payload = {
        'Product ID': pronostiaForm.productId || 'BEARING-EXP-1-3',
        'Type': 'H',
        'Air temperature [K]': 301.2,
        'Process temperature [K]': 311.5,
        'Rotational speed [rpm]': 1600,
        'Torque [Nm]': 48.0,
        'Tool wear [min]': 80,
        'ch_h_rms': Number(pronostiaForm.ch_h_rms),
        'ch_h_peak': Number(pronostiaForm.ch_h_peak),
        'ch_v_rms': Number(pronostiaForm.ch_v_rms),
        'ch_v_peak': Number(pronostiaForm.ch_v_peak),
        'ch_h_kurtosis': Number(pronostiaForm.ch_h_kurtosis),
        override_horizon_value: Number(pronostiaForm.horizonValue),
        override_horizon_unit: 'hours',
      };
    } else if (isCnc) {
      payload = {
        'Product ID': cncForm.productId || 'CNC-CYCLE-450',
        'Type': 'M',
        'Air temperature [K]': 299.5,
        'Process temperature [K]': 310.2,
        'Rotational speed [rpm]': 1420,
        'Torque [Nm]': 52.0,
        'Tool wear [min]': 110,
        'spindle_current': Number(cncForm.spindleCurrent),
        'adoc': Number(cncForm.adoc),
        'rdoc': Number(cncForm.rdoc),
        override_horizon_value: Number(cncForm.horizonValue),
        override_horizon_unit: 'cycles',
      };
    } else {
      payload = {
        'Product ID': ai4iForm.productId || 'L47180',
        'Type': ai4iForm.type,
        'Air temperature [K]': Number(ai4iForm.airTemperature),
        'Process temperature [K]': Number(ai4iForm.processTemperature),
        'Rotational speed [rpm]': Number(ai4iForm.rotationalSpeed),
        'Torque [Nm]': Number(ai4iForm.torque),
        'Tool wear [min]': Number(ai4iForm.toolWear),
      };
    }

    try {
      const res = await api.predictions.run(id, payload);
      setPredictResult(res);
      // Refresh predictions & machine
      const predRes = await api.predictions.getMachinePredictions(id, 1, 10);
      setPredictions(predRes.items || []);
      const mRes = await api.machines.get(id);
      setMachine(mRes.machine);
    } catch (err: any) {
      const statusPrefix = err?.status ? `[HTTP ${err.status}] ` : '';
      setPredictError(`${statusPrefix}${err?.message || 'Prediction execution failed.'}`);
    } finally {
      setPredictLoading(false);
    }
  };

  // Create Work Order
  const handleCreateWorkOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!id || !woForm.title) return;
    setWoSubmitting(true);
    try {
      await api.maintenance.create({
        machine_id: id,
        title: woForm.title,
        description: woForm.description,
        technician: woForm.technician,
        notes: woForm.notes,
      });
      setShowWorkOrderModal(false);
      setWoForm({ title: '', description: '', technician: '', notes: '' });
      const woRes = await api.maintenance.list({ machine_id: id, page_size: 20 });
      setWorkOrders(woRes.items || []);
    } catch (err: any) {
      alert(`Failed to create work order: ${err?.message}`);
    } finally {
      setWoSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="py-24 flex flex-col items-center justify-center gap-3">
        <RefreshCw className="w-8 h-8 text-blue-500 animate-spin" />
        <p className="text-sm text-slate-500 dark:text-slate-400">Loading machine diagnostics and ML telemetry...</p>
      </div>
    );
  }

  if (error || !machine) {
    return (
      <div className="py-16 text-center max-w-md mx-auto">
        <ShieldAlert className="w-12 h-12 text-red-500 mx-auto mb-3" />
        <h3 className="text-base font-bold text-slate-900 dark:text-white">Machine Not Found</h3>
        <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 mb-4">
          {error || `Asset identifier "${id}" does not exist in the platform.`}
        </p>
        <button
          onClick={() => navigate('/machines')}
          className="px-4 py-2 text-xs font-semibold rounded-xl bg-blue-600 text-white hover:bg-blue-500 transition-colors"
        >
          Return to Fleet
        </button>
      </div>
    );
  }

  // Derive latest prediction & metrics
  const latestPred: any = machine.latest_prediction || predictions[0] || null;
  const calibratedProb = latestPred?.calibrated_probability ?? latestPred?.failure_probability_calibrated ?? (machine as any).failure_probability;
  const probPct = calibratedProb != null ? `${(calibratedProb * 100).toFixed(1)}%` : '—';
  const riskState = machine.current_risk_state || machine.risk_state || latestPred?.alert_state || 'HEALTHY';

  const mType = (machine?.machine_type_name || machine?.machine_type?.name || '').toUpperCase();
  const mId = (machine?.machine_id || '').toUpperCase();
  const isPronostia = mType.includes('PRON') || mId.includes('PRON') || mType.includes('BEARING');
  const isCnc = mType.includes('CNC') || mId.includes('CNC');
  const isAi4i = !isPronostia && !isCnc;

  const currentHorizonVal = latestPred?.horizon?.horizon_value ?? latestPred?.horizon_value ?? (machine as any).rul_value;
  const currentHorizonUnit = latestPred?.horizon?.horizon_unit ?? latestPred?.horizon_unit ?? (machine as any).rul_unit ?? (isPronostia ? 'hours' : isCnc ? 'cycles' : '');
  const currentHorizonType = latestPred?.horizon?.horizon_type ?? latestPred?.horizon_type ?? (isAi4i ? 'NOT_SUPPORTED' : isPronostia ? 'RUL_HOURS' : 'RUL_CYCLES');
  const currentLSS = latestPred?.horizon?.latest_safe_start ?? latestPred?.latest_safe_start ?? (machine as any).latest_safe_start;
  const currentLSSUnit = latestPred?.horizon?.latest_safe_start_unit ?? latestPred?.latest_safe_start_unit ?? (machine as any).latest_safe_start_unit ?? currentHorizonUnit;

  // Synthetic trend line data from past predictions or fallback points
  const trendChartData = predictions.length > 0
    ? [...predictions].reverse().map((p: any, idx) => ({
        time: p.created_at ? new Date(p.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : `P${idx+1}`,
        prob: (p.calibrated_probability ?? p.failure_probability_calibrated) != null ? Number(((p.calibrated_probability ?? p.failure_probability_calibrated) * 100).toFixed(1)) : 0,
      }))
    : [
        { time: 'T-4', prob: 25 },
        { time: 'T-3', prob: 38 },
        { time: 'T-2', prob: 52 },
        { time: 'T-1', prob: 68 },
        { time: 'Latest', prob: calibratedProb != null ? Number((calibratedProb * 100).toFixed(1)) : 75 },
      ];

  // Latest sensor readings (backend returns raw_data on TelemetryRecord)
  const latestTelem = telemetry[0];
  const sensorData: Record<string, any> = (latestTelem?.raw_data || latestTelem?.sensor_data || {}) as Record<string, any>;
  const guidance = machine.guidance;

  const formatSensorEntries = (raw: Record<string, any>) =>
    Object.entries(raw).filter(([k, v]) => v !== null && v !== undefined && k !== 'Product ID' && k !== 'Type');

  return (
    <div className="space-y-6">
      {/* Back button & Breadcrumb */}
      <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
        <button
          onClick={() => navigate('/machines')}
          className="hover:text-blue-500 inline-flex items-center gap-1 transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Fleet
        </button>
        <span>/</span>
        <span className="text-slate-800 dark:text-slate-200 font-medium">{machine.name}</span>
      </div>

      {/* HEADER matching Visual Reference Panel 6 */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
        <div className="flex items-start gap-4">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-blue-500/20 to-blue-600/10 border border-blue-500/30 flex items-center justify-center text-blue-500 shrink-0 shadow-sm">
            <Cpu className="w-6 h-6" />
          </div>

          <div>
            <div className="flex items-center gap-2.5 flex-wrap">
              <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
                {machine.name}
              </h1>
              <RiskBadge state={riskState} size="sm" />
              <StatusBadge status={machine.operational_status || machine.status} />
            </div>

            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 flex items-center gap-2 flex-wrap">
              <span>{machine.machine_type_name || machine.machine_type?.name || 'Industrial Machine'}</span>
              <span>•</span>
              <span>{machine.plant_name || machine.plant?.name || 'Main Facility'}</span>
              <span>|</span>
              <span className="font-mono">Machine ID: {machine.machine_id}</span>
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            onClick={() => handleDownloadPdf()}
            disabled={pdfDownloading}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-600 dark:text-emerald-400 text-xs font-semibold transition-all shadow-sm disabled:opacity-50"
          >
            <FileDown className="w-4 h-4" />
            {pdfDownloading ? 'Generating PDF...' : 'Download PDF Report'}
          </button>

          <button
            onClick={() => setShowWorkOrderModal(true)}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold transition-all shadow-sm"
          >
            <Wrench className="w-4 h-4 text-amber-500" />
            Create Work Order
          </button>

          <button
            onClick={() => setShowPredictModal(true)}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition-all shadow-md shadow-blue-600/20"
          >
            <Play className="w-4 h-4 fill-white" />
            + New Prediction
          </button>
        </div>
      </div>

      {/* 7 TABS matching Panel 6 */}
      <div className="border-b border-slate-200 dark:border-slate-800 flex items-center gap-1 overflow-x-auto text-xs font-medium">
        {[
          { key: 'overview', label: 'Overview', icon: LayoutDashboardIcon },
          { key: 'telemetry', label: 'Telemetry', icon: Activity },
          { key: 'predictions', label: 'Predictions', icon: BarChart3 },
          { key: 'shap', label: 'SHAP Explanation', icon: Sparkles },
          { key: 'maintenance', label: 'Maintenance', icon: Wrench },
          { key: 'history', label: 'History / LSS', icon: Clock },
          { key: 'config', label: 'Configuration', icon: Settings },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.key;
          return (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key as any)}
              className={`flex items-center gap-2 px-4 py-3 border-b-2 whitespace-nowrap transition-all ${
                isActive
                  ? 'border-blue-500 text-blue-600 dark:text-blue-400 font-bold bg-blue-500/5'
                  : 'border-transparent text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {tab.label}
              {tab.key === 'maintenance' && workOrders.length > 0 && (
                <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                  {workOrders.length}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* TAB CONTENT */}

      {/* 1. OVERVIEW TAB */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          {(!latestPred && calibratedProb == null) && (
            <div className="p-5 rounded-2xl bg-blue-500/10 border border-blue-500/20 text-slate-800 dark:text-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h4 className="font-bold text-sm text-blue-600 dark:text-blue-400 flex items-center gap-2">
                  <Activity className="w-4 h-4" />
                  Asset Initialized — Pending Baseline Health Assessment
                </h4>
                <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
                  This physical machine asset is ready for monitoring. Run an initial health assessment to establish baseline failure probability, continuous/discrete RUL horizon, and SHAP attributions.
                </p>
              </div>
              <button
                onClick={() => setShowPredictModal(true)}
                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold text-xs transition-all shadow-md shadow-blue-500/20 whitespace-nowrap shrink-0"
              >
                Run Health Check & Estimate RUL
              </button>
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Left Card: Machine Physical Spec & Photo */}
            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex flex-col justify-between">
              <div>
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-3">
                  Asset Specification
                </h3>

                {/* Industrial Schematic Card */}
                <div className="relative h-44 rounded-xl bg-gradient-to-b from-slate-100 to-slate-200 dark:from-slate-800 dark:to-slate-950 border border-slate-200 dark:border-slate-800 flex items-center justify-center overflow-hidden mb-4">
                  <div className="text-center p-4">
                    <div className="w-16 h-16 mx-auto rounded-2xl bg-blue-500/10 border border-blue-500/30 flex items-center justify-center text-blue-500 mb-2 shadow-inner">
                      <Cpu className="w-8 h-8" />
                    </div>
                    <span className="text-xs font-mono font-bold text-slate-700 dark:text-slate-300">
                      {machine.machine_id}
                    </span>
                    <span className="block text-[10px] text-slate-500 dark:text-slate-400">
                      {machine.model || machine.machine_type_name || 'Industrial Asset'}
                    </span>
                  </div>
                </div>

                <div className="space-y-2.5 text-xs">
                  <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                    <span className="text-slate-400">Status</span>
                    <StatusBadge status={machine.operational_status || machine.status} />
                  </div>
                  <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                    <span className="text-slate-400">Risk State</span>
                    <RiskBadge state={riskState} size="sm" />
                  </div>
                  <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                    <span className="text-slate-400">Failure Probability</span>
                    <span className="font-mono font-bold text-slate-900 dark:text-white">{probPct}</span>
                  </div>
                  <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                    <span className="text-slate-400">Plant Facility</span>
                    <span className="font-medium text-slate-800 dark:text-slate-200">{machine.plant_name || machine.plant?.name || '—'}</span>
                  </div>
                  <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                    <span className="text-slate-400">Manufacturer</span>
                    <span className="text-slate-800 dark:text-slate-200">{machine.manufacturer || '—'}</span>
                  </div>
                  <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                    <span className="text-slate-400">Model</span>
                    <span className="font-mono text-slate-800 dark:text-slate-200">{machine.model || '—'}</span>
                  </div>
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-400">
                Created: {machine.created_at ? new Date(machine.created_at).toLocaleDateString() : '—'}
              </div>
            </div>

            {/* Middle & Right: Trend Chart & Prediction Summary */}
            <div className="lg:col-span-2 space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Prediction Summary KPI Card matching Panel 6 */}
                <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex flex-col justify-between">
                  <div>
                    <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                      Prediction Summary
                    </span>
                    <div className="mt-2 flex items-baseline gap-2">
                      <span className="text-4xl font-black font-mono text-slate-900 dark:text-white">
                        {probPct}
                      </span>
                      <span className="text-xs font-semibold text-red-500 flex items-center gap-0.5">
                        <TrendingUp className="w-3.5 h-3.5" />
                        Calibrated Risk
                      </span>
                    </div>

                    <div className="mt-4 space-y-2 text-xs">
                      <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                        <span className="text-slate-400">Risk State</span>
                        <RiskBadge riskState={riskState} size="sm" />
                      </div>
                      <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                        <span className="text-slate-400">RUL / Horizon</span>
                        <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">
                          {currentHorizonVal != null && currentHorizonType !== 'NOT_SUPPORTED'
                            ? `${currentHorizonVal} ${currentHorizonUnit || 'hours'}`
                            : isAi4i
                            ? 'Not available (Unsupported on Tabular AI4I)'
                            : 'Pending Initial Run'}
                        </span>
                      </div>
                      <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                        <span className="text-slate-400">Latest Safe Start (LSS)</span>
                        <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">
                          {currentLSS != null && currentHorizonType !== 'NOT_SUPPORTED'
                            ? `${currentLSS} ${currentLSSUnit || 'hours'}`
                            : 'Not available'}
                        </span>
                      </div>
                      <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                        <span className="text-slate-400">Production Model</span>
                        <span className="font-mono text-slate-600 dark:text-slate-300">
                          {latestPred?.model_version || latestPred?.model_name || '—'}
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-400">
                    Timestamp: {latestPred?.created_at ? new Date(latestPred.created_at).toLocaleString() : 'No run on file'}
                  </div>
                </div>

                {/* Sensor Readings Grid (Real telemetry, no fabricated fallbacks) */}
                <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex flex-col justify-between">
                  <div>
                    <span className="text-xs font-bold uppercase tracking-wider text-slate-400">
                      Key Sensor Readings (Latest)
                    </span>
                    {formatSensorEntries(sensorData).length === 0 ? (
                      <div className="py-10 text-center text-xs text-slate-400">
                        No telemetry observations ingested yet.
                      </div>
                    ) : (
                      <div className="grid grid-cols-2 gap-3 mt-3">
                        {formatSensorEntries(sensorData).slice(0, 6).map(([key, value]) => (
                          <div key={key} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-700/50">
                            <span className="text-[10px] text-slate-400 block truncate" title={key}>
                              {key}
                            </span>
                            <span className="text-sm font-bold font-mono text-slate-800 dark:text-slate-100">
                              {typeof value === 'number' ? Number(value.toFixed(3)) : String(value)}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-400">
                    Source record: {latestTelem?.source_record_id || (latestTelem ? 'Operational Live Ingest' : 'None')}
                  </div>
                </div>
              </div>

              {/* Failure Risk Trend Chart matching Panel 6 */}
              <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">
                    Failure Risk Trend
                  </h3>
                  <span className="text-xs text-slate-400">Calibrated Probability (%)</span>
                </div>

                <div className="h-44 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={trendChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
                      <XAxis dataKey="time" stroke="#64748b" fontSize={10} tickLine={false} />
                      <YAxis stroke="#64748b" fontSize={10} domain={[0, 100]} tickLine={false} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0f172a',
                          borderColor: '#1e293b',
                          borderRadius: '0.75rem',
                          color: '#fff',
                          fontSize: '11px',
                        }}
                      />
                      <Line
                        type="monotone"
                        dataKey="prob"
                        stroke="#ef4444"
                        strokeWidth={2.5}
                        dot={{ r: 3, fill: '#ef4444' }}
                        activeDot={{ r: 5 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </div>

          {/* Machine-Type Dangers & Required Maintenance Guidance */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Dangers & Failure Modes */}
            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm space-y-3">
              <div className="flex items-center justify-between">
                <h4 className="text-xs font-bold uppercase tracking-wider text-rose-500 flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4" />
                  Machine-Type Dangers & Failure Modes
                </h4>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-500">
                  {guidance?.display_name || machine.machine_type_name || 'Industrial Asset'}
                </span>
              </div>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">
                {guidance?.description || 'Known operational failure hazards and mechanical risks for this machine class.'}
              </p>
              <div className="space-y-2.5 pt-1">
                {(guidance?.dangers || []).map((d) => (
                  <div
                    key={d.code}
                    className="p-3 rounded-xl bg-rose-500/5 border border-rose-500/20 text-xs space-y-1"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-slate-900 dark:text-white">{d.title}</span>
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/15 text-rose-500">
                        {d.code} · {d.severity}
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-600 dark:text-slate-300 leading-relaxed">
                      {d.detail}
                    </p>
                  </div>
                ))}
              </div>
            </div>

            {/* Required Maintenance Suggestions & Safe Limits */}
            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex flex-col justify-between space-y-4">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-blue-500 flex items-center gap-2">
                    <ShieldCheck className="w-4 h-4" />
                    Required Maintenance Suggestions
                  </h4>
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${
                      riskState === 'RED' || riskState === 'OVERDUE'
                        ? 'bg-rose-500/15 text-rose-500'
                        : riskState === 'YELLOW' || riskState === 'ORANGE'
                        ? 'bg-amber-500/15 text-amber-500'
                        : 'bg-emerald-500/15 text-emerald-500'
                    }`}
                  >
                    {guidance?.urgency || 'Routine Monitoring'}
                  </span>
                </div>

                <ul className="space-y-2 text-xs">
                  {(guidance?.recommended_actions || []).map((act, idx) => (
                    <li
                      key={idx}
                      className="flex items-start gap-2.5 p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-700/50"
                    >
                      <CheckCircle2 className="w-4 h-4 text-blue-500 shrink-0 mt-0.5" />
                      <span className="text-slate-700 dark:text-slate-200 leading-relaxed">{act}</span>
                    </li>
                  ))}
                </ul>

                {guidance?.safe_limits && guidance.safe_limits.length > 0 && (
                  <div className="pt-2">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block mb-1.5">
                      Safe Operating Thresholds
                    </span>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px]">
                      {guidance.safe_limits.map((lim, i) => (
                        <div
                          key={i}
                          className="px-2.5 py-1.5 rounded-lg bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-700/60 flex justify-between gap-2"
                        >
                          <span className="text-slate-500 dark:text-slate-400">{lim.parameter}</span>
                          <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">{lim.safe_range}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              <button
                onClick={() => {
                  const firstAction = guidance?.recommended_actions?.[0] || 'Inspect machine components';
                  setWoForm({
                    title: `${guidance?.urgency || 'Maintenance'}: ${machine.name}`,
                    description: (guidance?.recommended_actions || []).join('\n'),
                    technician: '',
                    notes: firstAction,
                  });
                  setShowWorkOrderModal(true);
                }}
                className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition-colors inline-flex items-center justify-center gap-2"
              >
                <Wrench className="w-3.5 h-3.5" />
                Create Work Order from Maintenance Guidance
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 2. TELEMETRY TAB */}
      {activeTab === 'telemetry' && (
        <div className="space-y-4">
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">Telemetry Stream</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Latest operational sensor observations ingested for asset {machine.machine_id}
              </p>
            </div>
            <button
              onClick={() => setShowPredictModal(true)}
              className="px-3.5 py-1.5 rounded-xl bg-blue-600 text-white text-xs font-semibold hover:bg-blue-500 transition-colors"
            >
              Simulate Ingest & Predict
            </button>
          </div>

          <div className="rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm overflow-hidden">
            {telemetry.length === 0 ? (
              <div className="p-12 text-center text-xs text-slate-500 dark:text-slate-400">
                No telemetry records ingested yet for this machine asset.
              </div>
            ) : (
              <div className="overflow-x-auto">
                {(() => {
                  const sensorKeys = Array.from(
                    new Set(
                      telemetry.flatMap((t) =>
                        Object.keys((t.raw_data || t.sensor_data || {}) as Record<string, any>).filter(
                          (k) => k !== 'Product ID' && k !== 'Type'
                        )
                      )
                    )
                  ).slice(0, 7);
                  return (
                    <table className="w-full text-left text-xs">
                      <thead className="bg-slate-50 dark:bg-slate-950/40 text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800">
                        <tr>
                          <th className="py-3 px-4 whitespace-nowrap">Timestamp</th>
                          <th className="py-3 px-4 whitespace-nowrap">Source Record ID</th>
                          {sensorKeys.map((sk) => (
                            <th key={sk} className="py-3 px-4 whitespace-nowrap">
                              {sk}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60 font-mono">
                        {telemetry.map((t) => {
                          const rowSensors = (t.raw_data || t.sensor_data || {}) as Record<string, any>;
                          const tsMs = typeof t.timestamp === 'number' && t.timestamp < 1e12 ? t.timestamp * 1000 : t.timestamp;
                          return (
                            <tr key={t.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                              <td className="py-3 px-4 text-slate-700 dark:text-slate-300 font-sans whitespace-nowrap">
                                {new Date(tsMs).toLocaleString()}
                              </td>
                              <td className="py-3 px-4 text-slate-500 whitespace-nowrap">{t.source_record_id || '—'}</td>
                              {sensorKeys.map((sk) => (
                                <td key={sk} className="py-3 px-4 whitespace-nowrap">
                                  {rowSensors[sk] !== undefined && rowSensors[sk] !== null
                                    ? typeof rowSensors[sk] === 'number'
                                      ? Number(rowSensors[sk].toFixed(3))
                                      : String(rowSensors[sk])
                                    : '—'}
                                </td>
                              ))}
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  );
                })()}
              </div>
            )}
          </div>
        </div>
      )}

      {/* 3. PREDICTIONS TAB */}
      {activeTab === 'predictions' && (
        <div className="space-y-4">
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">Prediction History</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Log of ML inference passes, calibrated probabilities, and horizon assessments
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => handleDownloadPdf()}
                disabled={pdfDownloading}
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 text-xs font-semibold hover:bg-emerald-500/20 transition-colors disabled:opacity-50"
              >
                <FileDown className="w-3.5 h-3.5" />
                Download PDF Report
              </button>
              <button
                onClick={() => setShowPredictModal(true)}
                className="px-3.5 py-1.5 rounded-xl bg-blue-600 text-white text-xs font-semibold hover:bg-blue-500 transition-colors"
              >
                + Run Inference
              </button>
            </div>
          </div>

          <div className="rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm overflow-hidden">
            {predictions.length === 0 ? (
              <div className="p-12 text-center text-xs text-slate-500 dark:text-slate-400">
                No predictions recorded yet. Click "Run Inference" to execute the production ML model.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 dark:bg-slate-950/40 text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800">
                    <tr>
                      <th className="py-3 px-4 whitespace-nowrap">Date & Time</th>
                      <th className="py-3 px-4 whitespace-nowrap">Failure Probability</th>
                      <th className="py-3 px-4 whitespace-nowrap">Risk State</th>
                      <th className="py-3 px-4 whitespace-nowrap">Failure Horizon</th>
                      <th className="py-3 px-4 whitespace-nowrap">Horizon Unit</th>
                      <th className="py-3 px-4 whitespace-nowrap">Latest Safe Start</th>
                      <th className="py-3 px-4 whitespace-nowrap">Model</th>
                      <th className="py-3 px-4 text-right whitespace-nowrap">PDF Report</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
                    {predictions.map((p) => (
                      <tr key={p.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40 font-mono">
                        <td className="py-3 px-4 font-sans text-slate-700 dark:text-slate-300 whitespace-nowrap">
                          {p.created_at ? new Date(p.created_at).toLocaleString() : '—'}
                        </td>
                        <td className="py-3 px-4 font-bold text-slate-900 dark:text-white whitespace-nowrap">
                          {(p.calibrated_probability ?? (p as any).failure_probability_calibrated) != null ? `${((p.calibrated_probability ?? (p as any).failure_probability_calibrated) * 100).toFixed(1)}%` : '—'}
                        </td>
                        <td className="py-3 px-4 font-sans whitespace-nowrap">
                          <RiskBadge state={p.alert_state || 'HEALTHY'} size="sm" />
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          {(p.horizon?.horizon_value ?? p.horizon_value) != null && (p.horizon?.horizon_type ?? p.horizon_type) !== 'NOT_SUPPORTED'
                            ? (p.horizon?.horizon_value ?? p.horizon_value)
                            : isAi4i
                            ? 'Unsupported (AI4I)'
                            : '—'}
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          {p.horizon?.horizon_unit || p.horizon_unit || (isPronostia ? 'hours' : isCnc ? 'cycles' : '—')}
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          {(p.horizon?.latest_safe_start ?? p.latest_safe_start) != null && (p.horizon?.horizon_type ?? p.horizon_type) !== 'NOT_SUPPORTED'
                            ? (p.horizon?.latest_safe_start ?? p.latest_safe_start)
                            : '—'}
                        </td>
                        <td className="py-3 px-4 text-slate-500 whitespace-nowrap">{p.model_version || p.model_name || '—'}</td>
                        <td className="py-3 px-4 text-right font-sans whitespace-nowrap">
                          <button
                            onClick={() => handleDownloadPdf(p.id ?? p.prediction_id)}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700 hover:border-emerald-500 text-slate-600 dark:text-slate-300 hover:text-emerald-600 text-[11px] font-semibold transition-colors"
                          >
                            <FileDown className="w-3 h-3" />
                            PDF
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* 4. SHAP EXPLANATION TAB */}
      {activeTab === 'shap' && (
        <div className="space-y-6">
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-cyan-400" />
              SHAP Feature Contributions
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Statistical attribution visualizing how sensor observations influenced the production model's calibrated failure prediction.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
            <SHAPBarChart
              features={latestPred?.explanation?.top_features || latestPred?.shap_explanation?.top_features}
              shapValues={latestPred?.shap_values}
              baseValue={latestPred?.explanation?.base_value ?? latestPred?.shap_explanation?.base_value}
              method={latestPred?.explanation?.method || latestPred?.shap_explanation?.method || 'TreeSHAP'}
            />
          </div>
        </div>
      )}

      {/* 5. MAINTENANCE TAB */}
      {activeTab === 'maintenance' && (
        <div className="space-y-4">
          {guidance && (
            <div className="p-4 rounded-2xl bg-blue-500/5 border border-blue-500/20 text-xs space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  <ShieldCheck className="w-4 h-4 text-blue-500" />
                  Required Maintenance Checklist ({guidance.display_name})
                </span>
                <span className="font-semibold text-blue-600 dark:text-blue-400">{guidance.urgency}</span>
              </div>
              <ul className="list-disc pl-5 space-y-1 text-slate-600 dark:text-slate-300">
                {guidance.recommended_actions.map((act, idx) => (
                  <li key={idx}>{act}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">Active Maintenance Work Orders</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Scheduled and executed maintenance activities for machine {machine.name}
              </p>
            </div>
            <button
              onClick={() => setShowWorkOrderModal(true)}
              className="px-3.5 py-1.5 rounded-xl bg-blue-600 text-white text-xs font-semibold hover:bg-blue-500 transition-colors"
            >
              + Create Work Order
            </button>
          </div>

          <div className="rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm overflow-hidden">
            {workOrders.length === 0 ? (
              <div className="p-12 text-center text-xs text-slate-500 dark:text-slate-400">
                No active work orders for this machine.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 dark:bg-slate-950/40 text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800">
                    <tr>
                      <th className="py-3 px-4 whitespace-nowrap">Work Order ID</th>
                      <th className="py-3 px-4">Title & Scope</th>
                      <th className="py-3 px-4 whitespace-nowrap">Target Window</th>
                      <th className="py-3 px-4 whitespace-nowrap">Status</th>
                      <th className="py-3 px-4 whitespace-nowrap">Technician</th>
                      <th className="py-3 px-4 whitespace-nowrap">Created</th>
                      <th className="py-3 px-4 text-right whitespace-nowrap">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
                    {workOrders.map((wo) => (
                      <tr key={wo.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                        <td className="py-3 px-4 font-mono font-medium whitespace-nowrap">
                          {wo.work_order_id || `#${wo.id}`}
                        </td>
                        <td className="py-3 px-4 font-semibold text-slate-900 dark:text-white">{wo.title}</td>
                        <td className="py-3 px-4 font-mono whitespace-nowrap text-slate-600 dark:text-slate-300">
                          {wo.predicted_deadline != null
                            ? `${wo.predicted_deadline} ${wo.deadline_unit || ''}`.trim()
                            : '—'}
                        </td>
                        <td className="py-3 px-4 whitespace-nowrap">
                          <StatusBadge status={wo.status} />
                        </td>
                        <td className="py-3 px-4 text-slate-600 dark:text-slate-300 whitespace-nowrap">
                          {wo.technician || 'Unassigned'}
                        </td>
                        <td className="py-3 px-4 text-slate-400 whitespace-nowrap">
                          {wo.created_at ? new Date(wo.created_at).toLocaleDateString() : '—'}
                        </td>
                        <td className="py-3 px-4 text-right whitespace-nowrap">
                          <div className="inline-flex items-center gap-2">
                            {(wo.status === 'SCHEDULED' || wo.status === 'OVERDUE') && (
                              <button
                                onClick={async () => {
                                  await api.maintenance.update(String(wo.work_order_id || wo.id), { status: 'IN_PROGRESS' });
                                  const woRes = await api.maintenance.list({ machine_id: id!, page_size: 20 });
                                  setWorkOrders(woRes.items || []);
                                }}
                                className="text-blue-500 hover:underline text-xs font-semibold"
                              >
                                Start
                              </button>
                            )}
                            {wo.status === 'IN_PROGRESS' && (
                              <button
                                onClick={async () => {
                                  await api.maintenance.update(String(wo.work_order_id || wo.id), { status: 'COMPLETED' });
                                  const woRes = await api.maintenance.list({ machine_id: id!, page_size: 20 });
                                  setWorkOrders(woRes.items || []);
                                }}
                                className="text-emerald-500 hover:underline text-xs font-semibold"
                              >
                                Complete
                              </button>
                            )}
                            <button
                              onClick={() => navigate('/maintenance')}
                              className="text-slate-500 hover:text-blue-500 hover:underline text-xs font-medium"
                            >
                              Manage
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* 6. HISTORY / ADAPTIVE DEADLINES TAB */}
      {activeTab === 'history' && (
        <div className="space-y-6">
          <div className="p-4 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Clock className="w-4 h-4 text-blue-500" />
              Adaptive Maintenance Timeline
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Time-aware horizon estimation: Failure Horizon − Maintenance Duration − Safety Buffer = Latest Safe Start (LSS).
            </p>
          </div>

          <AdaptiveTimeline
            horizonValue={currentHorizonVal}
            horizonUnit={currentHorizonUnit}
            horizonType={currentHorizonType}
            maintenanceDuration={config?.maintenance_duration ?? (isCnc ? 15.0 : 6.0)}
            safetyBuffer={config?.safety_buffer ?? (isCnc ? 5.0 : 2.0)}
            latestSafeStart={currentLSS}
            riskState={riskState}
          />

          {deadlines.length > 0 && (
            <div className="rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm p-5">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-3">
                Deadline Revisions Log
              </h4>
              <div className="space-y-3">
                {deadlines.map((d) => (
                  <div key={d.id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-100 dark:border-slate-700/60 flex items-center justify-between text-xs">
                    <div>
                      <span className="font-semibold text-slate-800 dark:text-slate-200">
                        Revision #{d.id} · {d.trend || 'UPDATE'}
                      </span>
                      <p className="text-[11px] text-slate-400 mt-0.5">
                        New LSS: {d.new_deadline ?? '—'} {d.deadline_unit || ''}
                        {d.old_deadline != null ? ` (Prev: ${d.old_deadline} ${d.deadline_unit || ''})` : ''}
                        {d.reason ? ` — ${d.reason}` : ''}
                      </p>
                    </div>
                    <span className="text-[11px] text-slate-400 font-mono">
                      {d.created_at ? new Date(d.created_at).toLocaleString() : '—'}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* 7. CONFIGURATION TAB */}
      {activeTab === 'config' && (
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm max-w-2xl space-y-4 text-xs">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Settings className="w-4 h-4 text-blue-500" />
            Machine Maintenance Parameters
          </h3>
          <p className="text-slate-500 dark:text-slate-400">
            Hierarchy: Machine Override &gt; Machine Type Default &gt; Plant Default &gt; System Baseline.
          </p>

          <div className="grid grid-cols-2 gap-4 pt-2">
            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700">
              <span className="text-slate-400 block mb-1">Standard Maintenance Duration</span>
              <span className="text-base font-bold font-mono text-slate-900 dark:text-white">
                {config?.maintenance_duration ?? (isCnc ? 15.0 : 6.0)} {config?.unit || (isCnc ? 'cycles' : 'hours')}
              </span>
            </div>

            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700">
              <span className="text-slate-400 block mb-1">Adaptive Safety Buffer</span>
              <span className="text-base font-bold font-mono text-slate-900 dark:text-white">
                {config?.safety_buffer ?? (isCnc ? 5.0 : 2.0)} {config?.unit || (isCnc ? 'cycles' : 'hours')}
              </span>
            </div>

            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700">
              <span className="text-slate-400 block mb-1">Warning Safe-Window Thresholds (Yellow / Orange)</span>
              <span className="text-base font-bold font-mono text-amber-500">
                {config?.yellow_threshold ?? (isCnc ? 50 : 24)} / {config?.orange_threshold ?? (isCnc ? 25 : 12)} {config?.unit || (isCnc ? 'cycles' : 'hours')}
              </span>
            </div>

            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700">
              <span className="text-slate-400 block mb-1">Critical Window / Risk Override</span>
              <span className="text-base font-bold font-mono text-red-500">
                {config?.red_threshold ?? (isCnc ? 10 : 4)} {config?.unit || (isCnc ? 'cycles' : 'hours')} · {config?.risk_threshold_override != null ? `${(config.risk_threshold_override * 100).toFixed(0)}%` : '70%'}
              </span>
            </div>
          </div>
        </div>
      )}

      {/* NEW PREDICTION MODAL */}
      {showPredictModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-in fade-in">
          <div className="w-full max-w-lg rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  <Play className="w-4 h-4 text-blue-500" />
                  Run ML Model Inference ({machine.machine_id})
                </h3>
                <span className="text-[11px] text-slate-400 font-mono mt-0.5 block">
                  {isPronostia
                    ? 'Domain: PRONOSTIA Bearing Vibration (pronostia_lgbm_rul_v1)'
                    : isCnc
                    ? 'Domain: CNC High-Speed Milling (cnc_xgb_cycles_v1)'
                    : 'Domain: AI4I Tabular Machining (ai4i_lgbm_classifier_v1)'}
                </span>
              </div>
              <button
                onClick={() => {
                  setShowPredictModal(false);
                  setPredictResult(null);
                  setPredictError(null);
                }}
                className="p-1 text-slate-400 hover:text-slate-600 dark:hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {predictError && (
              <div className="mt-4 p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs flex items-start gap-2.5">
                <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
                <div>
                  <span className="font-bold block">Inference Execution Failed</span>
                  <span className="mt-0.5 block">{predictError}</span>
                </div>
              </div>
            )}

            {predictResult ? (
              <div className="mt-4 space-y-4 text-xs">
                <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-500">
                  <span className="font-bold block text-sm">Inference Succeeded!</span>
                  <span>Production model calibrated output recorded to operational database.</span>
                </div>

                <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 space-y-2.5 font-mono">
                  <div className="flex justify-between">
                    <span className="text-slate-400 font-sans">Calibrated Risk:</span>
                    <span className="font-bold text-slate-900 dark:text-white">
                      {((predictResult.calibrated_probability ?? predictResult.failure_probability_calibrated ?? 0) * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400 font-sans">Alert State:</span>
                    <RiskBadge state={predictResult.alert_state || 'HEALTHY'} size="sm" />
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400 font-sans">Failure Horizon:</span>
                    <span className="font-bold">
                      {predictResult.horizon_value != null && predictResult.horizon_type !== 'NOT_SUPPORTED'
                        ? `${predictResult.horizon_value} ${predictResult.horizon_unit}`
                        : 'Not available (Unsupported on AI4I)'}
                    </span>
                  </div>
                  {predictResult.latest_safe_start != null && (
                    <div className="flex justify-between">
                      <span className="text-slate-400 font-sans">Latest Safe Start (LSS):</span>
                      <span className="font-bold text-amber-500">
                        {predictResult.latest_safe_start} {predictResult.latest_safe_start_unit || predictResult.horizon_unit}
                      </span>
                    </div>
                  )}
                </div>

                <div className="flex gap-2">
                  <button
                    onClick={() => handleDownloadPdf(predictResult.prediction_id ?? predictResult.id)}
                    disabled={pdfDownloading}
                    className="flex-1 py-2.5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-600 dark:text-emerald-400 font-semibold transition-colors inline-flex items-center justify-center gap-1.5"
                  >
                    <FileDown className="w-4 h-4" />
                    Download PDF Report
                  </button>
                  <button
                    onClick={() => {
                      setShowPredictModal(false);
                      setPredictResult(null);
                      setPredictError(null);
                    }}
                    className="flex-1 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold transition-colors"
                  >
                    Close & View Diagnostics
                  </button>
                </div>
              </div>
            ) : (
              <form onSubmit={handleRunPrediction} className="mt-4 space-y-3.5 text-xs">
                {isPronostia ? (
                  /* PRONOSTIA BEARING TELEMETRY FORM */
                  <div className="space-y-3">
                    <div className="p-3 rounded-xl bg-blue-500/10 border border-blue-500/20 text-blue-400 text-[11px] leading-relaxed">
                      Continuous bearing vibration degradation tracking. Predicts Remaining Useful Life in genuine <strong>HOURS</strong>.
                    </div>
                    <div className="grid grid-cols-2 gap-3 font-mono">
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Bearing Test ID
                        </label>
                        <input
                          type="text"
                          required
                          value={pronostiaForm.productId}
                          onChange={(e) => setPronostiaForm({ ...pronostiaForm, productId: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Horizontal RMS (ch_h_rms) [g]
                        </label>
                        <input
                          type="number"
                          step="0.01"
                          required
                          value={pronostiaForm.ch_h_rms}
                          onChange={(e) => setPronostiaForm({ ...pronostiaForm, ch_h_rms: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Horizontal Peak (ch_h_peak) [g]
                        </label>
                        <input
                          type="number"
                          step="0.01"
                          required
                          value={pronostiaForm.ch_h_peak}
                          onChange={(e) => setPronostiaForm({ ...pronostiaForm, ch_h_peak: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Vertical RMS (ch_v_rms) [g]
                        </label>
                        <input
                          type="number"
                          step="0.01"
                          required
                          value={pronostiaForm.ch_v_rms}
                          onChange={(e) => setPronostiaForm({ ...pronostiaForm, ch_v_rms: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Vertical Peak (ch_v_peak) [g]
                        </label>
                        <input
                          type="number"
                          step="0.01"
                          required
                          value={pronostiaForm.ch_v_peak}
                          onChange={(e) => setPronostiaForm({ ...pronostiaForm, ch_v_peak: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Observed Horizon [hours]
                        </label>
                        <input
                          type="number"
                          step="0.1"
                          required
                          value={pronostiaForm.horizonValue}
                          onChange={(e) => setPronostiaForm({ ...pronostiaForm, horizonValue: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white text-blue-500 font-bold"
                        />
                      </div>
                    </div>
                  </div>
                ) : isCnc ? (
                  /* CNC MILLING TELEMETRY FORM */
                  <div className="space-y-3">
                    <div className="p-3 rounded-xl bg-purple-500/10 border border-purple-500/20 text-purple-400 text-[11px] leading-relaxed">
                      Discrete milling cut progression. Predicts remaining cutting lifespan in <strong>CYCLES</strong>.
                    </div>
                    <div className="grid grid-cols-2 gap-3 font-mono">
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Cycle Batch ID
                        </label>
                        <input
                          type="text"
                          required
                          value={cncForm.productId}
                          onChange={(e) => setCncForm({ ...cncForm, productId: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Spindle Current [A]
                        </label>
                        <input
                          type="number"
                          step="0.1"
                          required
                          value={cncForm.spindleCurrent}
                          onChange={(e) => setCncForm({ ...cncForm, spindleCurrent: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Axial Depth of Cut (ADOC) [mm]
                        </label>
                        <input
                          type="number"
                          step="0.1"
                          required
                          value={cncForm.adoc}
                          onChange={(e) => setCncForm({ ...cncForm, adoc: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Radial Depth of Cut (RDOC) [mm]
                        </label>
                        <input
                          type="number"
                          step="0.1"
                          required
                          value={cncForm.rdoc}
                          onChange={(e) => setCncForm({ ...cncForm, rdoc: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div className="col-span-2">
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Remaining Cutting Horizon [cycles]
                        </label>
                        <input
                          type="number"
                          step="1"
                          required
                          value={cncForm.horizonValue}
                          onChange={(e) => setCncForm({ ...cncForm, horizonValue: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white text-purple-400 font-bold"
                        />
                      </div>
                    </div>
                  </div>
                ) : (
                  /* AI4I TABULAR TELEMETRY FORM */
                  <div className="space-y-3">
                    <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700 text-[11px] text-slate-500 dark:text-slate-400 leading-relaxed">
                      AI4I Milling telemetry features. Predicts calibrated failure probability. <em>(RUL is Unsupported on tabular AI4I dataset)</em>.
                    </div>
                    <div className="grid grid-cols-2 gap-3 font-mono">
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Tool Type
                        </label>
                        <select
                          value={ai4iForm.type}
                          onChange={(e) => setAi4iForm({ ...ai4iForm, type: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        >
                          <option value="L">L - Low (50% variant)</option>
                          <option value="M">M - Medium (30% variant)</option>
                          <option value="H">H - High (20% variant)</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Product ID
                        </label>
                        <input
                          type="text"
                          required
                          value={ai4iForm.productId}
                          onChange={(e) => setAi4iForm({ ...ai4iForm, productId: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Air Temperature [K]
                        </label>
                        <input
                          type="number"
                          step="0.1"
                          required
                          value={ai4iForm.airTemperature}
                          onChange={(e) => setAi4iForm({ ...ai4iForm, airTemperature: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Process Temperature [K]
                        </label>
                        <input
                          type="number"
                          step="0.1"
                          required
                          value={ai4iForm.processTemperature}
                          onChange={(e) => setAi4iForm({ ...ai4iForm, processTemperature: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Rotational Speed [RPM]
                        </label>
                        <input
                          type="number"
                          step="1"
                          required
                          value={ai4iForm.rotationalSpeed}
                          onChange={(e) => setAi4iForm({ ...ai4iForm, rotationalSpeed: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div>
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Torque [Nm]
                        </label>
                        <input
                          type="number"
                          step="0.1"
                          required
                          value={ai4iForm.torque}
                          onChange={(e) => setAi4iForm({ ...ai4iForm, torque: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                      <div className="col-span-2">
                        <label className="block text-slate-700 dark:text-slate-300 font-sans font-medium mb-1">
                          Tool Wear [min]
                        </label>
                        <input
                          type="number"
                          step="1"
                          required
                          value={ai4iForm.toolWear}
                          onChange={(e) => setAi4iForm({ ...ai4iForm, toolWear: e.target.value })}
                          className="w-full px-3 py-1.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white"
                        />
                      </div>
                    </div>
                  </div>
                )}

                <div className="pt-3 flex items-center justify-end gap-3 border-t border-slate-200 dark:border-slate-800 font-sans">
                  <button
                    type="button"
                    onClick={() => {
                      setShowPredictModal(false);
                      setPredictResult(null);
                      setPredictError(null);
                    }}
                    className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 font-medium"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={predictLoading}
                    className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold shadow-md shadow-blue-600/20 disabled:opacity-50"
                  >
                    {predictLoading ? 'Computing ML Inference...' : 'Execute Prediction'}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}

      {/* CREATE WORK ORDER MODAL */}
      {showWorkOrderModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-in fade-in">
          <div className="w-full max-w-md rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Wrench className="w-4 h-4 text-blue-500" />
                Create Work Order for {machine.name}
              </h3>
              <button
                onClick={() => setShowWorkOrderModal(false)}
                className="p-1 text-slate-400 hover:text-slate-600 dark:hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateWorkOrder} className="mt-4 space-y-3 text-xs">
              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Work Order Title *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Urgent Spindle & Bearing Inspection"
                  value={woForm.title}
                  onChange={(e) => setWoForm({ ...woForm, title: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Assigned Technician
                </label>
                <input
                  type="text"
                  placeholder="e.g. John Doe (Shift Lead)"
                  value={woForm.technician}
                  onChange={(e) => setWoForm({ ...woForm, technician: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                  Description / Intervention Tasks
                </label>
                <textarea
                  rows={3}
                  placeholder="Action instructions and component inspection checks..."
                  value={woForm.description}
                  onChange={(e) => setWoForm({ ...woForm, description: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div className="pt-3 flex items-center justify-end gap-3 border-t border-slate-200 dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowWorkOrderModal(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={woSubmitting}
                  className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold shadow-md shadow-blue-600/20 disabled:opacity-50"
                >
                  {woSubmitting ? 'Creating...' : 'Dispatch Order'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

// Helper icon
function LayoutDashboardIcon(props: any) {
  return (
    <svg
      {...props}
      xmlns="http://www.w3.org/2000/svg"
      width="24"
      height="24"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <rect width="7" height="9" x="3" y="3" rx="1" />
      <rect width="7" height="5" x="14" y="3" rx="1" />
      <rect width="7" height="9" x="14" y="12" rx="1" />
      <rect width="7" height="5" x="3" y="16" rx="1" />
    </svg>
  );
}
