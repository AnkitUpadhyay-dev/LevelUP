import React from 'react';

interface GlowCardProps {
  children: React.ReactNode;
  className?: string;
  glowColor?: 'cyan' | 'purple' | 'gold' | 'emerald' | 'crimson' | 'none';
  onClick?: () => void;
}

export const GlowCard: React.FC<GlowCardProps> = ({
  children,
  className = '',
  glowColor = 'cyan',
  onClick,
}) => {
  const glowClasses = {
    cyan: 'border-cyan-500/30 hover:border-cyan-400/60 shadow-[0_0_15px_rgba(0,240,255,0.08)] hover:shadow-[0_0_25px_rgba(0,240,255,0.18)]',
    purple: 'border-purple-500/30 hover:border-purple-400/60 shadow-[0_0_15px_rgba(168,85,247,0.08)] hover:shadow-[0_0_25px_rgba(168,85,247,0.18)]',
    gold: 'border-amber-500/30 hover:border-amber-400/60 shadow-[0_0_15px_rgba(245,158,11,0.08)] hover:shadow-[0_0_25px_rgba(245,158,11,0.18)]',
    emerald: 'border-emerald-500/30 hover:border-emerald-400/60 shadow-[0_0_15px_rgba(16,185,129,0.08)] hover:shadow-[0_0_25px_rgba(16,185,129,0.18)]',
    crimson: 'border-rose-500/30 hover:border-rose-400/60 shadow-[0_0_15px_rgba(244,63,94,0.08)] hover:shadow-[0_0_25px_rgba(244,63,94,0.18)]',
    none: 'border-slate-800',
  }[glowColor];

  return (
    <div
      onClick={onClick}
      className={`relative bg-[#0F172A]/80 backdrop-blur-md border rounded-xl p-5 transition-all duration-300 ${glowClasses} ${
        onClick ? 'cursor-pointer' : ''
      } ${className}`}
    >
      {/* Corner accent lights */}
      <div className="absolute top-0 left-0 w-2 h-2 border-t-2 border-l-2 border-cyan-400/80 rounded-tl-sm pointer-events-none" />
      <div className="absolute top-0 right-0 w-2 h-2 border-t-2 border-r-2 border-cyan-400/80 rounded-tr-sm pointer-events-none" />
      <div className="absolute bottom-0 left-0 w-2 h-2 border-b-2 border-l-2 border-cyan-400/80 rounded-bl-sm pointer-events-none" />
      <div className="absolute bottom-0 right-0 w-2 h-2 border-b-2 border-r-2 border-cyan-400/80 rounded-br-sm pointer-events-none" />
      {children}
    </div>
  );
};
