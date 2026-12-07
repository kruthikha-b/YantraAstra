import React from 'react';
import { useNavigate } from 'react-router-dom';
import { RiskBadge } from './RiskBadge';
import { Cpu, ArrowRight } from 'lucide-react';
import type { RiskState } from '../types';

interface MachineAttentionCardProps {
  machineId: string;
  name: string;
  machineType?: string;
  riskState: RiskState | string;
  failureProbability?: number | null;
  imageUrl?: string;
}

export const MachineAttentionCard: React.FC<MachineAttentionCardProps> = ({
  machineId,
  name,
  machineType = 'Industrial Asset',
  riskState,
  failureProbability,
}) => {
  const navigate = useNavigate();

  const formattedRisk =
    failureProbability !== null && failureProbability !== undefined
      ? `${(failureProbability * 100).toFixed(1)}%`
      : '—';

  return (
    <div
      onClick={() => navigate(`/machines/${machineId}`)}
      className="group cursor-pointer rounded-2xl bg-white dark:bg-[#131d36] border border-slate-200 dark:border-slate-800/80 p-4 transition-all duration-200 hover:shadow-lg hover:border-blue-500/40 flex flex-col justify-between"
    >
      <div>
        <div className="flex items-start justify-between gap-2">
          <div>
            <h4 className="text-sm font-bold text-slate-900 dark:text-white font-mono group-hover:text-blue-500 transition-colors">
              {machineId}
            </h4>
            <p className="text-xs text-slate-500 dark:text-slate-400 truncate max-w-[140px]">
              {name || machineType}
            </p>
          </div>
          <RiskBadge state={riskState} />
        </div>

        {/* Technical Asset Graphic Thumbnail */}
        <div className="my-3.5 h-24 rounded-xl bg-gradient-to-b from-slate-100 to-slate-200/50 dark:from-slate-800/50 dark:to-slate-900/60 border border-slate-200/60 dark:border-slate-800/60 flex items-center justify-center p-3 overflow-hidden relative">
          <div className="absolute inset-0 bg-blue-500/5 group-hover:bg-blue-500/10 transition-colors" />
          <div className="flex flex-col items-center justify-center text-slate-400 dark:text-slate-500 group-hover:scale-105 transition-transform">
            <Cpu className="w-10 h-10 text-blue-500/80 mb-1" />
            <span className="text-[10px] font-mono uppercase tracking-wider text-slate-500 dark:text-slate-400">
              {machineType}
            </span>
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between pt-2 border-t border-slate-100 dark:border-slate-800/60 text-xs">
        <div>
          <span className="text-slate-500 dark:text-slate-400">Risk: </span>
          <span
            className={`font-bold font-mono ${
              riskState === 'RED' || riskState === 'OVERDUE'
                ? 'text-rose-500'
                : riskState === 'YELLOW' || riskState === 'ORANGE'
                ? 'text-amber-500'
                : 'text-emerald-500'
            }`}
          >
            {formattedRisk}
          </span>
        </div>

        <span className="inline-flex items-center text-blue-600 dark:text-blue-400 font-medium group-hover:translate-x-0.5 transition-transform">
          Details <ArrowRight className="w-3.5 h-3.5 ml-1" />
        </span>
      </div>
    </div>
  );
};
