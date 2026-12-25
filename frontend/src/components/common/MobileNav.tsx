import React, { useEffect } from 'react';
import { NavLink, Link, useNavigate } from 'react-router-dom';
import type { LucideIcon } from 'lucide-react';
import {
  LayoutDashboard, Swords, TrendingUp, Bot, Settings,
  Calendar, Dumbbell, QrCode, X, Shield, Sparkles, ArrowLeftRight
} from 'lucide-react';
import { useAuthStore } from '../../store/authStore';

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  exact?: boolean;
}

export const PRIMARY_NAV_ITEMS: NavItem[] = [
  { to: '/', label: 'Home', icon: LayoutDashboard, exact: true },
  { to: '/quests', label: 'Quests', icon: Swords },
  { to: '/progression', label: 'Progress', icon: TrendingUp },
  { to: '/coach', label: 'AI Coach', icon: Bot },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const EXTRA_NAV_ITEMS: NavItem[] = [
  { to: '/schedule', label: 'Schedule & Free Slots', icon: Calendar },
  { to: '/habits-workouts', label: 'Habits & Workouts', icon: Dumbbell },
];

export const MobileBottomNav: React.FC = () => {
  return (
    <nav
      aria-label="Mobile Navigation"
      className="lg:hidden fixed bottom-0 left-0 right-0 z-40 bg-[#0B0F19]/95 backdrop-blur-lg border-t border-[#1F293D] pb-[env(safe-area-inset-bottom,0px)]"
    >
      <div className="grid grid-cols-5 h-16 max-w-lg mx-auto">
        {PRIMARY_NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.exact}
              className={({ isActive }) =>
                `flex flex-col items-center justify-center gap-1 px-1 text-[10px] font-mono transition-colors ${
                  isActive
                    ? 'text-cyan-400 font-bold'
                    : 'text-slate-400 hover:text-slate-200'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <div
                    className={`p-1.5 rounded-xl transition-all ${
                      isActive ? 'bg-cyan-950/80 border border-cyan-500/40 shadow-[0_0_12px_rgba(0,240,255,0.2)]' : ''
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                  </div>
                  <span className="truncate max-w-full">{item.label}</span>
                </>
              )}
            </NavLink>
          );
        })}
      </div>
    </nav>
  );
};

interface MobileDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  onOpenQR: () => void;
}

export const MobileDrawer: React.FC<MobileDrawerProps> = ({ isOpen, onClose, onOpenQR }) => {
  const { user, switchProfile } = useAuthStore();
  const navigate = useNavigate();
  const profile = user?.profile;
  const level = profile?.level || 1;
  const rank = profile?.rank || 'E';
  const currentXp = profile?.current_xp || 0;
  const xpToNext = profile?.xp_to_next_level || 100;
  const tokens = profile?.recovery_tokens ?? 3;
  const xpPct = Math.min(Math.round((currentXp / Math.max(xpToNext, 1)) * 100), 100);

  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div className="lg:hidden fixed inset-0 z-50 flex">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/70 backdrop-blur-sm"
        onClick={onClose}
      />

      {/* Left Slide-Out Panel */}
      <aside className="relative z-10 w-72 max-w-[82vw] bg-[#0B0F19] border-r border-[#1F293D] h-full flex flex-col p-4 overflow-y-auto shadow-2xl">
        {/* Drawer Header */}
        <div className="flex items-center justify-between pb-4 mb-4 border-b border-slate-800">
          <Link to="/" onClick={onClose} className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 flex items-center justify-center">
              <Sparkles className="w-4 h-4 text-slate-950 fill-slate-950" />
            </div>
            <span className="font-extrabold text-lg tracking-wider font-hud text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 to-purple-400">
              LEVELUP
            </span>
          </Link>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-slate-400 hover:text-white"
            aria-label="Close menu"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Navigation Links */}
        <nav className="space-y-1 flex-1">
          <div className="px-3 pb-1 text-[10px] font-mono uppercase text-slate-500">
            Core Modules
          </div>
          {PRIMARY_NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.exact}
                onClick={onClose}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                    isActive
                      ? 'bg-gradient-to-r from-cyan-950/80 to-blue-950/40 border border-cyan-500/40 text-cyan-300'
                      : 'text-slate-300 hover:bg-[#161F33]'
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}

          <div className="px-3 pt-4 pb-1 text-[10px] font-mono uppercase text-slate-500">
            Tools &amp; Routines
          </div>
          {EXTRA_NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={onClose}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                    isActive
                      ? 'bg-gradient-to-r from-cyan-950/80 to-blue-950/40 border border-cyan-500/40 text-cyan-300'
                      : 'text-slate-300 hover:bg-[#161F33]'
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}

          <button
            type="button"
            onClick={() => {
              onClose();
              onOpenQR();
            }}
            className="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium text-cyan-300 hover:bg-cyan-950/40 transition-all"
          >
            <QrCode className="w-4 h-4 shrink-0" />
            <span>Share / Mobile QR</span>
          </button>

          {user && (
            <button
              type="button"
              onClick={() => {
                onClose();
                switchProfile();
                navigate('/login');
              }}
              className="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium text-amber-300 hover:bg-amber-950/40 transition-all"
            >
              <ArrowLeftRight className="w-4 h-4 shrink-0" />
              <span>Switch Profile</span>
            </button>
          )}
        </nav>

        {/* Hunter Status Mini Card */}
        {user && (
          <div className="mt-4 p-3.5 rounded-xl bg-[#111827] border border-slate-800 space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                <span className="text-xs font-bold text-white">Lv.{level}</span>
                <span className="text-[10px] font-mono text-amber-400 font-bold bg-amber-950/60 px-1.5 py-0.5 rounded-md border border-amber-500/30">
                  RANK {rank}
                </span>
              </div>
              <div className="flex items-center gap-1 text-[11px] text-amber-300 font-mono">
                <Shield className="w-3.5 h-3.5 text-amber-400" />
                <span>{tokens}</span>
              </div>
            </div>
            <div className="w-full h-1.5 bg-slate-900 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-cyan-400 to-blue-500 rounded-full transition-all duration-500"
                style={{ width: `${xpPct}%` }}
              />
            </div>
            <p className="text-[10px] text-slate-400 font-mono">
              {currentXp} / {xpToNext} XP ({xpPct}%)
            </p>
          </div>
        )}
      </aside>
    </div>
  );
};
