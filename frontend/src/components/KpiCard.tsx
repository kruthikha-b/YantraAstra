import React from 'react';

interface KpiCardProps {
  label: string;
  value: number | string;
  subtext?: string;
  icon: React.ReactNode;
  iconBgColor?: string;
  variant?: 'default' | 'healthy' | 'warning' | 'critical' | 'overdue' | 'workorder';
  trend?: string;
}

export const KpiCard: React.FC<KpiCardProps> = ({
  label,
  value,
  subtext,
  icon,
  iconBgColor = 'bg-blue-500/10 text-blue-500',
  variant = 'default',
  trend,
}) => {
  const borderHighlight = {
    default: 'hover:border-blue-500/30',
    healthy: 'hover:border-emerald-500/30',
    warning: 'hover:border-amber-500/30',
    critical: 'hover:border-rose-500/30',
    overdue: 'hover:border-red-500/40',
    workorder: 'hover:border-indigo-500/30',
  }[variant];

  return (
    <div
      className={`p-5 rounded-2xl bg-white dark:bg-[#131d36] border border-slate-200 dark:border-slate-800/80 shadow-sm transition-all duration-200 hover:shadow-md ${borderHighlight}`}
    >
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
            {label}
          </p>
          <h3 className="mt-2 text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white font-mono">
            {value}
          </h3>
        </div>

        <div className={`p-2.5 rounded-xl flex items-center justify-center ${iconBgColor}`}>
          {icon}
        </div>
      </div>

      {(subtext || trend) && (
        <div className="mt-3 flex items-center gap-2 text-xs font-medium text-slate-500 dark:text-slate-400">
          {trend && (
            <span
              className={
                trend.startsWith('+')
                  ? 'text-emerald-500 font-semibold'
                  : trend.startsWith('-')
                  ? 'text-rose-500 font-semibold'
                  : 'text-slate-400'
              }
            >
              {trend}
            </span>
          )}
          {subtext && <span>{subtext}</span>}
        </div>
      )}
    </div>
  );
};
