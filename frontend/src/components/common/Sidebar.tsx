import React from 'react';
import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Swords, TrendingUp, Bot, Settings } from 'lucide-react';
import { useAuthStore } from '../../store/authStore';

const navItems = [
  { to: '/', label: 'Home', icon: LayoutDashboard, exact: true },
  { to: '/quests', label: 'My Quests', icon: Swords },
  { to: '/progression', label: 'Progress', icon: TrendingUp },
  { to: '/coach', label: 'AI Coach', icon: Bot },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const Sidebar: React.FC = () => {
  const { user } = useAuthStore();
  const profile = user?.profile;
  const level = profile?.level || 1;
  const rank = profile?.rank || 'E';
  const currentXp = profile?.current_xp || 0;
  const xpToNext = profile?.xp_to_next_level || 100;
  const xpPct = Math.min(Math.round((currentXp / Math.max(xpToNext, 1)) * 100), 100);

  return (
    <aside className="w-56 bg-[#0B0F19] border-r border-[#1F293D] min-h-[calc(100vh-65px)] flex flex-col p-4 shrink-0 hidden lg:flex">
      <nav className="space-y-1 flex-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.exact}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all group ${
                  isActive
                    ? 'bg-gradient-to-r from-cyan-950/80 to-blue-950/40 border border-cyan-500/40 text-cyan-300 shadow-[0_0_15px_rgba(0,240,255,0.12)]'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-[#161F33]'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Icon
                    className={`w-4 h-4 transition-colors ${
                      isActive ? 'text-cyan-400' : 'text-slate-400 group-hover:text-slate-200'
                    }`}
                  />
                  <span>{item.label}</span>
                  {isActive && (
                    <span className="ml-auto w-1.5 h-1.5 rounded-full bg-cyan-400 shadow-[0_0_8px_rgba(0,240,255,0.8)]" />
                  )}
                </>
              )}
            </NavLink>
          );
        })}
      </nav>

      {/* Live Level / XP Mini Card */}
      <div className="mt-auto p-3 rounded-xl bg-[#111827] border border-slate-800 space-y-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
            <span className="text-xs font-bold text-white">Lv.{level}</span>
            <span className="text-[10px] font-mono text-amber-400 font-bold bg-amber-950/60 px-1.5 py-0.5 rounded-md border border-amber-500/30">
              {rank}
            </span>
          </div>
          <span className="text-[10px] font-mono text-slate-400">{xpPct}%</span>
        </div>
        <div className="w-full h-1.5 bg-slate-900 rounded-full overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-cyan-400 to-blue-500 rounded-full transition-all duration-500"
            style={{ width: `${xpPct}%` }}
          />
        </div>
        <p className="text-[10px] text-slate-500 font-mono">{currentXp} / {xpToNext} XP</p>
      </div>
    </aside>
  );
};
