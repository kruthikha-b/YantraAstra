import React from 'react';

interface LogoProps {
  className?: string;
  size?: 'sm' | 'md' | 'lg';
  showTagline?: boolean;
}

export const Logo: React.FC<LogoProps> = ({ className = '', size = 'md', showTagline = false }) => {
  const pixelDimensions = {
    sm: 28,
    md: 36,
    lg: 44,
  };

  const dim = pixelDimensions[size];

  const textClasses = {
    sm: 'text-base',
    md: 'text-lg',
    lg: 'text-xl',
  };

  return (
    <div className={`inline-flex items-center gap-2.5 select-none ${className}`}>
      {/* Industrial Precision Gear-Neural Icon with strict explicit dimensions */}
      <div
        style={{
          width: `${dim}px`,
          height: `${dim}px`,
          minWidth: `${dim}px`,
          minHeight: `${dim}px`,
          maxWidth: `${dim}px`,
          maxHeight: `${dim}px`,
        }}
        className="flex-shrink-0 relative flex items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 via-blue-700 to-cyan-600 shadow-md shadow-blue-500/20 text-white overflow-hidden p-1.5"
      >
        <svg
          viewBox="0 0 24 24"
          width="100%"
          height="100%"
          fill="none"
          stroke="currentColor"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
          style={{ display: 'block', width: '100%', height: '100%', maxWidth: '100%', maxHeight: '100%' }}
        >
          {/* Outer Industrial Cog Teeth */}
          <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
          {/* Inner Geometric AI Node Core */}
          <circle cx="12" cy="12" r="4" strokeWidth="2.5" />
          <path d="M12 10v4M10 12h4" strokeWidth="2" />
        </svg>
      </div>

      <div className="flex flex-col text-left">
        <span
          className={`font-black tracking-wider uppercase bg-gradient-to-r from-blue-600 via-blue-500 to-cyan-500 dark:from-white dark:via-blue-100 dark:to-cyan-400 bg-clip-text text-transparent font-mono leading-none ${textClasses[size]}`}
        >
          YANTRAASTRA
        </span>
        {showTagline && (
          <span className="text-[10px] font-semibold tracking-wider text-slate-500 dark:text-slate-400 uppercase mt-0.5 leading-tight">
            Predict. Explain. Act in Time.
          </span>
        )}
      </div>
    </div>
  );
};
