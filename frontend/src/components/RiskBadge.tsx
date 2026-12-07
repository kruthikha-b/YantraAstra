import React from 'react';
import type { RiskState } from '../types';
import { AlertCircle, AlertTriangle, CheckCircle, Clock } from 'lucide-react';

export interface RiskBadgeProps {
  state?: RiskState | string;
  riskState?: RiskState | string;
  size?: 'sm' | 'md' | 'lg' | string;
  className?: string;
  showIcon?: boolean;
}

export const RiskBadge: React.FC<RiskBadgeProps> = ({
  state,
  riskState,
  size = 'md',
  className = '',
  showIcon = true,
}) => {
  const rawState = state || riskState || 'GREEN';
  const normalized = rawState.toUpperCase();

  const sizeClasses = size === 'sm' ? 'text-[10px] px-2 py-0.5' : 'text-xs px-2.5 py-0.5';
  const iconSize = size === 'sm' ? 'w-3 h-3' : 'w-3.5 h-3.5';

  switch (normalized) {
    case 'GREEN':
    case 'HEALTHY':
      return (
        <span
          className={`inline-flex items-center gap-1.5 rounded-full font-semibold bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 ${sizeClasses} ${className}`}
        >
          {showIcon && <CheckCircle className={`${iconSize} text-emerald-500`} />}
          HEALTHY
        </span>
      );
    case 'YELLOW':
    case 'WARNING':
      return (
        <span
          className={`inline-flex items-center gap-1.5 rounded-full font-semibold bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/20 ${sizeClasses} ${className}`}
        >
          {showIcon && <AlertTriangle className={`${iconSize} text-amber-500`} />}
          WARNING
        </span>
      );
    case 'ORANGE':
      return (
        <span
          className={`inline-flex items-center gap-1.5 rounded-full font-semibold bg-orange-500/15 text-orange-600 dark:text-orange-400 border border-orange-500/20 ${sizeClasses} ${className}`}
        >
          {showIcon && <AlertTriangle className={`${iconSize} text-orange-500`} />}
          ELEVATED
        </span>
      );
    case 'RED':
    case 'CRITICAL':
      return (
        <span
          className={`inline-flex items-center gap-1.5 rounded-full font-semibold bg-rose-500/15 text-rose-600 dark:text-rose-400 border border-rose-500/20 ${sizeClasses} ${className}`}
        >
          {showIcon && <AlertCircle className={`${iconSize} text-rose-500`} />}
          CRITICAL
        </span>
      );
    case 'OVERDUE':
      return (
        <span
          className={`inline-flex items-center gap-1.5 rounded-full font-semibold bg-red-600/20 text-red-500 border border-red-600/40 animate-pulse ${sizeClasses} ${className}`}
        >
          {showIcon && <Clock className={`${iconSize} text-red-500`} />}
          OVERDUE
        </span>
      );
    default:
      return (
        <span
          className={`inline-flex items-center gap-1.5 rounded-full font-medium bg-slate-500/10 text-slate-500 border border-slate-500/20 ${sizeClasses} ${className}`}
        >
          {normalized}
        </span>
      );
  }
};
