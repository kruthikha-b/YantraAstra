import React from 'react';
import type { SHAPFeature } from '../types';
import { Info } from 'lucide-react';

export interface SHAPBarChartProps {
  features?: SHAPFeature[];
  shapValues?: Record<string, number> | SHAPFeature[];
  baseValue?: number | null;
  method?: string;
}

export const SHAPBarChart: React.FC<SHAPBarChartProps> = ({
  features,
  shapValues,
  baseValue,
  method = 'TreeSHAP',
}) => {
  // Normalize features from either prop
  let normalizedFeatures: SHAPFeature[] = [];

  if (features && Array.isArray(features)) {
    normalizedFeatures = features;
  } else if (shapValues) {
    if (Array.isArray(shapValues)) {
      normalizedFeatures = shapValues;
    } else if (typeof shapValues === 'object') {
      normalizedFeatures = Object.entries(shapValues).map(([feat, attr]) => ({
        feature: feat,
        feature_name: feat,
        attribution: Number(attr),
        shap_contribution: Number(attr),
      }));
    }
  }

  // Clean empty state instead of fabricated numbers
  if (normalizedFeatures.length === 0) {
    return (
      <div className="py-12 text-center space-y-2 text-xs text-slate-500 dark:text-slate-400">
        <Info className="w-8 h-8 text-slate-400 mx-auto" />
        <p className="font-semibold text-slate-700 dark:text-slate-200">
          No SHAP Feature Attributions Available
        </p>
        <p className="max-w-md mx-auto">
          Run a classification prediction for this machine to compute local TreeSHAP feature contributions.
        </p>
      </div>
    );
  }

  // Calculate max absolute attribution to scale bars
  const maxAbs = Math.max(
    ...normalizedFeatures.map((f) => Math.abs(f.attribution ?? f.shap_contribution ?? 0)),
    0.001
  );

  return (
    <div className="space-y-6">
      {/* Method & Base Value Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-4 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 text-xs">
        <div>
          <span className="text-slate-500 dark:text-slate-400">Attribution Method: </span>
          <span className="font-semibold text-slate-800 dark:text-white font-mono">{method}</span>
        </div>
        {baseValue !== undefined && baseValue !== null && (
          <div>
            <span className="text-slate-500 dark:text-slate-400">Model Expected Value (E[f(x)]): </span>
            <span className="font-semibold text-slate-800 dark:text-white font-mono">
              {baseValue.toFixed(4)}
            </span>
          </div>
        )}
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded bg-rose-500" />
            <span className="text-slate-600 dark:text-slate-300">Increases Risk</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded bg-emerald-500" />
            <span className="text-slate-600 dark:text-slate-300">Decreases Risk</span>
          </div>
        </div>
      </div>

      {/* Feature Attribution Rows */}
      <div className="space-y-4">
        {normalizedFeatures.map((feat, idx) => {
          const name = feat.feature_name || feat.feature;
          const attr = feat.attribution ?? feat.shap_contribution ?? 0;
          const val = feat.feature_value ?? feat.value;
          const isPositive = attr > 0;
          const pctWidth = Math.min(Math.round((Math.abs(attr) / maxAbs) * 100), 100);

          return (
            <div key={idx} className="group p-3 rounded-xl hover:bg-slate-50/80 dark:hover:bg-slate-800/30 transition-colors">
              <div className="flex items-center justify-between text-xs mb-1.5">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-slate-400 dark:text-slate-500 font-bold w-4">
                    #{idx + 1}
                  </span>
                  <span className="font-semibold text-slate-900 dark:text-white font-mono">
                    {name}
                  </span>
                  {val !== undefined && (
                    <span className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-[11px] text-slate-600 dark:text-slate-400 font-mono">
                      val: {typeof val === 'number' ? val.toFixed(2) : val}
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-2 font-mono text-xs font-bold">
                  <span className={isPositive ? 'text-rose-500' : 'text-emerald-500'}>
                    {attr > 0 ? `+${attr.toFixed(4)}` : attr.toFixed(4)}
                  </span>
                </div>
              </div>

              {/* Bidirectional Bar Container */}
              <div className="grid grid-cols-2 gap-1 h-3.5 bg-slate-100 dark:bg-slate-800/80 rounded-full overflow-hidden p-0.5">
                {/* Left side (negative - decreases risk) */}
                <div className="flex justify-end">
                  {!isPositive && (
                    <div
                      className="h-full bg-emerald-500 rounded-l-full transition-all duration-300"
                      style={{ width: `${pctWidth}%` }}
                    />
                  )}
                </div>

                {/* Right side (positive - increases risk) */}
                <div className="flex justify-start">
                  {isPositive && (
                    <div
                      className="h-full bg-rose-500 rounded-r-full transition-all duration-300"
                      style={{ width: `${pctWidth}%` }}
                    />
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Mandatory Statistical Interpretation Disclaimer */}
      <div className="flex items-start gap-3 p-4 rounded-xl bg-blue-50 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-900/60 text-xs text-blue-900 dark:text-blue-300">
        <Info className="w-5 h-5 flex-shrink-0 text-blue-500 mt-0.5" />
        <p>
          <strong className="font-semibold">Statistical Model Attribution Disclaimer:</strong> These values represent local feature contributions from TreeSHAP explaining how input telemetry shifted model failure probability. They are statistical model attributions and should not be interpreted as direct physical root causes.
        </p>
      </div>
    </div>
  );
};
