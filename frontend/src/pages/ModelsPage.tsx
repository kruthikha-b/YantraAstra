import React, { useState, useEffect } from 'react';
import { api } from '../api/client';
import {
  Boxes,
  RefreshCw,
  CheckCircle2,
} from 'lucide-react';
import type { ModelMetadata } from '../types';

export const ModelsPage: React.FC = () => {
  const [models, setModels] = useState<ModelMetadata[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchModels = async () => {
    setLoading(true);
    try {
      const res = await api.models.list();
      setModels(res.models || []);
    } catch (err) {
      console.warn('Failed to load models:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchModels();
  }, []);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Model Registry & Governance
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Production ML inference engines, calibrated failure probability ensembles, and horizon estimation models
          </p>
        </div>

        <button
          onClick={fetchModels}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs font-semibold transition-colors self-start md:self-auto"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh Registry
        </button>
      </div>

      {/* Model Cards */}
      {loading ? (
        <div className="py-20 flex flex-col items-center justify-center gap-3">
          <RefreshCw className="w-8 h-8 text-blue-500 animate-spin" />
          <p className="text-sm text-slate-500 dark:text-slate-400">Loading model registry...</p>
        </div>
      ) : models.length === 0 ? (
        <div className="p-12 text-center rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 text-xs text-slate-500 dark:text-slate-400">
          No registered models found in backend registry.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {models.map((m, idx) => {
            const modelName = m.model_name || m.name || `Model-${idx + 1}`;
            const metricsObj = m.evaluation_metrics || m.metrics;

            return (
              <div
                key={modelName}
                className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm flex flex-col justify-between hover:border-blue-500/40 transition-all group"
              >
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <div className="w-10 h-10 rounded-xl bg-blue-500/10 text-blue-500 flex items-center justify-center shrink-0">
                      <Boxes className="w-5 h-5" />
                    </div>
                    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 text-emerald-500">
                      <CheckCircle2 className="w-3 h-3" />
                      {m.status || 'Active Production'}
                    </span>
                  </div>

                  <h3 className="text-base font-bold text-slate-900 dark:text-white group-hover:text-blue-500 transition-colors font-mono">
                    {modelName}
                  </h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                    {m.description || 'Production ML model trained for time-aware predictive maintenance.'}
                  </p>

                  <div className="mt-4 space-y-2 text-xs">
                    <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                      <span className="text-slate-400">Model Type</span>
                      <span className="font-semibold text-slate-700 dark:text-slate-200 font-mono">
                        {m.model_type || m.task_type || 'Classification Ensemble'}
                      </span>
                    </div>

                    <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                      <span className="text-slate-400">Target Dataset</span>
                      <span className="font-semibold text-slate-700 dark:text-slate-200 font-mono">
                        {m.dataset || 'AI4I 2020'}
                      </span>
                    </div>

                    <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                      <span className="text-slate-400">Version</span>
                      <span className="font-mono text-slate-700 dark:text-slate-200">{m.version || 'v1.0.0'}</span>
                    </div>

                    <div className="flex justify-between py-1 border-b border-slate-100 dark:border-slate-800/60">
                      <span className="text-slate-400">Calibration</span>
                      <span className="font-mono text-emerald-500">Isotonic / Sigmoid Calibrated</span>
                    </div>
                  </div>

                  {/* Validation Metrics if exposed */}
                  {metricsObj && Object.keys(metricsObj).length > 0 && (
                    <div className="mt-4 p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-700/60 text-xs font-mono">
                      <span className="text-[10px] text-slate-400 block font-sans mb-1 uppercase font-semibold">
                        Validation Performance
                      </span>
                      <div className="grid grid-cols-2 gap-2">
                        {Object.entries(metricsObj).map(([k, v]: [string, any]) => (
                          <div key={k} className="flex justify-between">
                            <span className="text-slate-500">{k}:</span>
                            <span className="font-bold text-slate-800 dark:text-slate-100">
                              {typeof v === 'number' ? v.toFixed(4) : String(v)}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-400 flex justify-between">
                  <span>Domain: {m.task_type || 'Binary Failure Risk'}</span>
                  <span>Production Ready</span>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
