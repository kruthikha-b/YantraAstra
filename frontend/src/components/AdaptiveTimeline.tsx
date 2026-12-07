import React from 'react';
import { Clock, ShieldCheck, Wrench, AlertTriangle, Info } from 'lucide-react';

interface AdaptiveTimelineProps {
  horizonValue: number | null | undefined;
  horizonUnit?: string | null;
  horizonType?: string | null;
  latestSafeStart: number | null | undefined;
  latestSafeStartUnit?: string | null;
  maintenanceDuration?: number | null;
  safetyBuffer?: number | null;
  isOverdue?: boolean;
  riskState?: string;
}

export const AdaptiveTimeline: React.FC<AdaptiveTimelineProps> = ({
  horizonValue,
  horizonUnit,
  horizonType,
  latestSafeStart,
  latestSafeStartUnit,
  maintenanceDuration = 6.0,
  safetyBuffer = 2.0,
  isOverdue = false,
}) => {
  // AI4I Non-Fabrication Protection
  if (horizonType === 'NOT_SUPPORTED' || horizonValue === null || horizonValue === undefined) {
    return (
      <div className="p-6 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 text-center space-y-2">
        <div className="inline-flex p-3 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-400">
          <Info className="w-6 h-6" />
        </div>
        <h4 className="text-sm font-semibold text-slate-800 dark:text-slate-200">
          Continuous RUL Horizon Not Supported
        </h4>
        <p className="text-xs text-slate-500 dark:text-slate-400 max-w-md mx-auto">
          This machine type operates on cross-sectional tabular telemetry (e.g., AI4I dataset). A continuous run-to-failure degradation curve and Latest Safe Start are strictly unavailable without continuous sensor streaming.
        </p>
      </div>
    );
  }

  const unit = horizonUnit || latestSafeStartUnit || 'hours';
  const duration = maintenanceDuration || 6.0;
  const buffer = safetyBuffer || 2.0;
  const lss = latestSafeStart !== null && latestSafeStart !== undefined ? latestSafeStart : horizonValue - duration - buffer;

  return (
    <div className="p-6 rounded-2xl bg-white dark:bg-[#131d36] border border-slate-200 dark:border-slate-800/80 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 dark:border-slate-800/60 pb-4">
        <div>
          <h4 className="text-sm font-bold text-slate-900 dark:text-white uppercase tracking-wider font-mono">
            Time-Aware Adaptive Deadline
          </h4>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Formula: LSS = Horizon ({horizonValue.toFixed(1)} {unit}) − Duration ({duration.toFixed(1)} {unit}) − Buffer ({buffer.toFixed(1)} {unit})
          </p>
        </div>

        <div className={`px-3 py-1 rounded-full text-xs font-bold font-mono ${
          isOverdue || lss <= 0
            ? 'bg-rose-500/20 text-rose-500 border border-rose-500/30 animate-pulse'
            : lss <= 4
            ? 'bg-amber-500/20 text-amber-500 border border-amber-500/30'
            : 'bg-emerald-500/20 text-emerald-500 border border-emerald-500/30'
        }`}>
          {isOverdue || lss <= 0 ? 'OVERDUE' : lss <= 4 ? 'CRITICAL WINDOW' : 'SAFE INTERVENTION WINDOW'}
        </div>
      </div>

      {/* 4-Step Decision Flow Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 relative">
        {/* Step 1: Predicted Horizon */}
        <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700/60 flex flex-col justify-between">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider">1. Predicted Failure</span>
            <AlertTriangle className="w-4 h-4 text-amber-500" />
          </div>
          <div>
            <div className="text-2xl font-black text-slate-900 dark:text-white font-mono">
              {horizonValue.toFixed(1)}
            </div>
            <p className="text-xs text-slate-500 font-mono">{unit} until functional failure</p>
          </div>
        </div>

        {/* Step 2: Maintenance Duration */}
        <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700/60 flex flex-col justify-between">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider">2. Action Duration</span>
            <Wrench className="w-4 h-4 text-blue-500" />
          </div>
          <div>
            <div className="text-2xl font-black text-blue-600 dark:text-blue-400 font-mono">
              −{duration.toFixed(1)}
            </div>
            <p className="text-xs text-slate-500 font-mono">{unit} required for repair</p>
          </div>
        </div>

        {/* Step 3: Safety Buffer */}
        <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700/60 flex flex-col justify-between">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider">3. Safety Buffer</span>
            <ShieldCheck className="w-4 h-4 text-indigo-500" />
          </div>
          <div>
            <div className="text-2xl font-black text-indigo-600 dark:text-indigo-400 font-mono">
              −{buffer.toFixed(1)}
            </div>
            <p className="text-xs text-slate-500 font-mono">{unit} operational contingency</p>
          </div>
        </div>

        {/* Step 4: Latest Safe Start (LSS) */}
        <div className={`p-4 rounded-xl border flex flex-col justify-between shadow-sm ${
          lss <= 4
            ? 'bg-rose-500/10 border-rose-500/30'
            : 'bg-emerald-500/10 border-emerald-500/30'
        }`}>
          <div className="flex items-center justify-between mb-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-900 dark:text-white">
              4. Latest Safe Start
            </span>
            <Clock className={`w-4 h-4 ${lss <= 4 ? 'text-rose-500' : 'text-emerald-500'}`} />
          </div>
          <div>
            <div className={`text-2xl font-black font-mono ${lss <= 4 ? 'text-rose-500' : 'text-emerald-500'}`}>
              {lss > 0 ? lss.toFixed(1) : '0.0'}
            </div>
            <p className="text-xs font-medium text-slate-600 dark:text-slate-300 font-mono">
              {unit} remaining to begin repair
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
