import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Shield, Volume2, VolumeX, Bell, User, LogOut, ChevronDown,
  Sparkles, Award, QrCode, Menu, ArrowLeftRight
} from 'lucide-react';
import { useAuthStore } from '../../store/authStore';
import { useQuestStore } from '../../store/questStore';
import { api } from '../../services/api';
import { NotificationItem } from '../../types';
import { InstallAppModal } from './InstallAppModal';
import { MobileDrawer } from './MobileNav';

export const Navbar: React.FC = () => {
  const { user, logout, switchProfile } = useAuthStore();
  const { soundEnabled, toggleSound } = useQuestStore();
  const navigate = useNavigate();

  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [showNotifs, setShowNotifs] = useState(false);
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [showMobileDrawer, setShowMobileDrawer] = useState(false);
  const [showInstallQR, setShowInstallQR] = useState(false);
  const [deferredPrompt, setDeferredPrompt] = useState<any>(null);

  useEffect(() => {
    const handler = (e: any) => {
      e.preventDefault();
      setDeferredPrompt(e);
    };
    window.addEventListener('beforeinstallprompt', handler);
    return () => window.removeEventListener('beforeinstallprompt', handler);
  }, []);

  const handleInstallPWA = async () => {
    if (!deferredPrompt) return;
    deferredPrompt.prompt();
    const { outcome } = await deferredPrompt.userChoice;
    if (outcome === 'accepted') {
      setDeferredPrompt(null);
    }
  };

  const profile = user?.profile;
  const level = profile?.level || 1;
  const rank = profile?.rank || 'E';
  const currentXp = profile?.current_xp || 0;
  const xpToNext = profile?.xp_to_next_level || 100;
  const tokens = profile?.recovery_tokens ?? 3;
  const xpPercent = Math.min(Math.round((currentXp / Math.max(xpToNext, 1)) * 100), 100);

  const fetchNotifs = async () => {
    try {
      const data = await api.notifications.getAll();
      setNotifications(data);
    } catch (err) {
      // ignore
    }
  };

  useEffect(() => {
    if (user) {
      fetchNotifs();
    }
  }, [user]);

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const handleMarkAllRead = async () => {
    try {
      await api.notifications.markAllRead();
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    } catch (err) {
      // ignore
    }
  };

  const handleSwitchProfile = () => {
    setShowUserMenu(false);
    switchProfile();
    navigate('/login');
  };

  const handleLogout = () => {
    setShowUserMenu(false);
    logout();
    navigate('/login');
  };

  return (
    <header className="sticky top-0 z-40 w-full bg-[#0B0F19]/90 backdrop-blur-md border-b border-[#1F293D] px-3 sm:px-6 py-2.5 sm:py-3">
      {(showNotifs || showUserMenu) && (
        <div
          className="fixed inset-0 z-30"
          onClick={() => {
            setShowNotifs(false);
            setShowUserMenu(false);
          }}
        />
      )}
      <div className="max-w-7xl mx-auto flex items-center justify-between gap-2 sm:gap-4 relative z-40">
        {/* Left: Mobile Menu Button + Brand / Logo */}
        <div className="flex items-center gap-2 min-w-0">
          {user && (
            <button
              type="button"
              onClick={() => {
                setShowNotifs(false);
                setShowUserMenu(false);
                setShowMobileDrawer(true);
              }}
              className="lg:hidden p-2 rounded-lg bg-[#161F33] hover:bg-[#1E293B] border border-slate-800 text-slate-200 hover:text-cyan-400 transition-colors shrink-0"
              aria-label="Open menu"
            >
              <Menu className="w-4 h-4" />
            </button>
          )}
          <Link to="/" className="flex items-center gap-2 sm:gap-2.5 group min-w-0">
            <div className="w-8 h-8 sm:w-10 sm:h-10 rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 flex items-center justify-center shadow-[0_0_15px_rgba(0,240,255,0.4)] group-hover:scale-105 transition-transform shrink-0">
              <Sparkles className="w-4 h-4 sm:w-5 sm:h-5 text-slate-950 fill-slate-950" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-1.5">
                <span className="font-extrabold text-lg sm:text-xl tracking-wider font-hud text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 via-blue-200 to-purple-400 truncate">
                  LEVELUP
                </span>
                <span className="hidden sm:inline-block text-[10px] px-1.5 py-0.5 rounded bg-cyan-950 border border-cyan-500/40 text-cyan-400 font-mono">
                  SYSTEM
                </span>
              </div>
              <p className="text-[10px] text-slate-400 font-mono tracking-tight hidden sm:block">
                REAL-LIFE LEVELING PLATFORM
              </p>
            </div>
          </Link>
        </div>

        {/* Center: Player Status Bar (Only when logged in) */}
        {user && (
          <div className="hidden md:flex items-center gap-6 bg-[#111827]/80 border border-slate-800 rounded-full px-5 py-1.5 shadow-inner">
            {/* Level & Rank Badge */}
            <div className="flex items-center gap-2.5">
              <div className="flex items-center gap-1 bg-cyan-950/60 border border-cyan-500/40 px-2.5 py-0.5 rounded-full">
                <span className="text-xs font-mono text-cyan-400 font-bold">LVL</span>
                <span className="text-sm font-bold text-white font-hud">{level}</span>
              </div>

              <div className="flex items-center gap-1 bg-purple-950/60 border border-purple-500/40 px-2.5 py-0.5 rounded-full">
                <span className="text-xs font-mono text-purple-400 font-bold">RANK</span>
                <span className="text-sm font-bold text-purple-300 font-hud">{rank}</span>
              </div>
            </div>

            {/* XP Bar */}
            <div className="flex flex-col w-36">
              <div className="flex justify-between text-[10px] text-slate-400 font-mono mb-1">
                <span>XP PROGRESS</span>
                <span>{xpPercent}%</span>
              </div>
              <div className="w-full h-2 bg-slate-900 rounded-full overflow-hidden border border-slate-800">
                <div
                  className="h-full bg-gradient-to-r from-cyan-400 to-blue-500 rounded-full transition-all duration-500"
                  style={{ width: `${xpPercent}%` }}
                />
              </div>
            </div>

            {/* Recovery Tokens */}
            <div className="flex items-center gap-1.5 text-xs text-amber-400 font-medium" title="Recovery Tokens protect your streaks">
              <Shield className="w-4 h-4 text-amber-400 fill-amber-400/20" />
              <span>{tokens}</span>
            </div>
          </div>
        )}

        {/* Right Actions */}
        <div className="flex items-center gap-1.5 sm:gap-3 shrink-0">
          {/* PWA Install Button (shows when installable) */}
          {deferredPrompt && (
            <button
              onClick={handleInstallPWA}
              className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-gradient-to-r from-purple-600 to-cyan-500 hover:from-purple-500 hover:to-cyan-400 text-slate-950 font-bold text-xs font-hud uppercase tracking-wider shadow-[0_0_15px_rgba(168,85,247,0.3)] transition-all animate-pulse"
              title="Install LEVELUP as Desktop/Mobile App"
            >
              <Sparkles className="w-3.5 h-3.5" /> Install App
            </button>
          )}

          {/* Install on Phone (QR) — desktop/tablet shortcut (also in mobile drawer & user menu) */}
          <button
            type="button"
            onClick={() => setShowInstallQR(true)}
            className="hidden sm:flex items-center gap-1.5 px-2.5 py-2 rounded-lg bg-[#161F33] hover:bg-[#1E293B] border border-slate-800 hover:border-cyan-500/40 text-slate-300 hover:text-cyan-400 transition-colors text-xs font-mono"
            title="Scan QR Code to Install on Phone"
          >
            <QrCode className="w-4 h-4" />
            <span className="hidden md:inline">Phone QR</span>
          </button>

          {/* Sound Toggle */}
          <button
            onClick={toggleSound}
            className="p-2 rounded-lg bg-[#161F33] hover:bg-[#1E293B] border border-slate-800 text-slate-300 hover:text-cyan-400 transition-colors"
            title={soundEnabled ? 'Disable System Audio' : 'Enable System Audio'}
          >
            {soundEnabled ? <Volume2 className="w-4 h-4" /> : <VolumeX className="w-4 h-4 text-slate-500" />}
          </button>

          {user ? (
            <>
              {/* Notification Bell */}
              <div className="relative">
                <button
                  onClick={() => {
                    setShowUserMenu(false);
                    setShowNotifs(!showNotifs);
                  }}
                  className="p-2 rounded-lg bg-[#161F33] hover:bg-[#1E293B] border border-slate-800 text-slate-300 hover:text-cyan-400 transition-colors relative"
                  aria-label="Notifications"
                >
                  <Bell className="w-4 h-4" />
                  {unreadCount > 0 && (
                    <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-cyan-500 text-[10px] text-slate-950 font-bold flex items-center justify-center animate-pulse">
                      {unreadCount}
                    </span>
                  )}
                </button>

                {/* Notifications Dropdown (viewport-safe on mobile) */}
                {showNotifs && (
                  <div className="fixed sm:absolute left-3 right-3 sm:left-auto sm:right-0 top-[60px] sm:top-full sm:mt-2 w-auto sm:w-80 bg-[#111827] border border-cyan-500/30 rounded-xl shadow-2xl p-4 z-50">
                    <div className="flex items-center justify-between pb-2 mb-2 border-b border-slate-800">
                      <span className="text-xs font-bold text-cyan-300 uppercase tracking-wider font-mono">
                        System Feed
                      </span>
                      {unreadCount > 0 && (
                        <button
                          onClick={handleMarkAllRead}
                          className="text-[10px] text-slate-400 hover:text-cyan-300 transition-colors"
                        >
                          Mark all read
                        </button>
                      )}
                    </div>
                    <div className="max-h-64 overflow-y-auto space-y-2">
                      {notifications.length === 0 ? (
                        <p className="text-xs text-slate-500 text-center py-4">No notifications yet.</p>
                      ) : (
                        notifications.map((n) => (
                          <div
                            key={n.id}
                            className={`p-2.5 rounded-lg text-xs transition-colors ${
                              n.is_read ? 'bg-slate-900/50 text-slate-400' : 'bg-cyan-950/40 text-cyan-200 border border-cyan-500/30'
                            }`}
                          >
                            <div className="font-bold text-slate-200">{n.title}</div>
                            <div className="text-[11px] mt-0.5 opacity-90">{n.message}</div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                )}
              </div>

              {/* User Dropdown */}
              <div className="relative">
                <button
                  onClick={() => {
                    setShowNotifs(false);
                    setShowUserMenu(!showUserMenu);
                  }}
                  className="flex items-center gap-1.5 sm:gap-2 p-1 sm:p-1.5 sm:pl-2 rounded-xl bg-[#161F33] hover:bg-[#1E293B] border border-slate-800 text-slate-200 transition-colors"
                  aria-label="Profile menu"
                >
                  <div className="w-7 h-7 rounded-lg bg-cyan-950 border border-cyan-500/50 flex items-center justify-center text-xs font-bold text-cyan-300 font-mono">
                    {user.name.charAt(0).toUpperCase()}
                  </div>
                  <span className="text-xs font-medium hidden sm:block max-w-[110px] truncate">{user.name}</span>
                  <ChevronDown className="w-3.5 h-3.5 text-slate-400 hidden sm:block" />
                </button>

                {showUserMenu && (
                  <div className="fixed sm:absolute left-3 right-3 sm:left-auto sm:right-0 top-[60px] sm:top-full sm:mt-2 w-auto sm:w-56 bg-[#111827] border border-slate-800 rounded-xl shadow-2xl p-2 z-50 space-y-1">
                    <div className="px-3 py-2 border-b border-slate-800">
                      <p className="text-xs font-bold text-slate-200 truncate">{user.name}</p>
                      <p className="text-[10px] text-slate-400 font-mono truncate">{user.email}</p>
                      <div className="md:hidden mt-1.5 flex items-center gap-2 text-[10px] font-mono">
                        <span className="px-1.5 py-0.5 rounded bg-cyan-950/70 border border-cyan-500/30 text-cyan-300">
                          LVL {level}
                        </span>
                        <span className="px-1.5 py-0.5 rounded bg-purple-950/70 border border-purple-500/30 text-purple-300">
                          RANK {rank}
                        </span>
                        <span className="px-1.5 py-0.5 rounded bg-amber-950/60 border border-amber-500/30 text-amber-300">
                          {tokens} Shields
                        </span>
                      </div>
                    </div>
                    <Link
                      to="/progression"
                      onClick={() => setShowUserMenu(false)}
                      className="w-full flex items-center gap-2 px-3 py-2.5 rounded-lg text-xs text-slate-300 hover:bg-cyan-950 hover:text-cyan-300 transition-colors"
                    >
                      <Award className="w-3.5 h-3.5 shrink-0" /> Character Progression
                    </Link>
                    <Link
                      to="/settings"
                      onClick={() => setShowUserMenu(false)}
                      className="w-full flex items-center gap-2 px-3 py-2.5 rounded-lg text-xs text-slate-300 hover:bg-cyan-950 hover:text-cyan-300 transition-colors"
                    >
                      <User className="w-3.5 h-3.5 shrink-0" /> System Settings
                    </Link>
                    <button
                      type="button"
                      onClick={() => {
                        setShowUserMenu(false);
                        setShowInstallQR(true);
                      }}
                      className="w-full sm:hidden flex items-center gap-2 px-3 py-2.5 rounded-lg text-xs text-cyan-300 hover:bg-cyan-950 transition-colors"
                    >
                      <QrCode className="w-3.5 h-3.5 shrink-0" /> Share / Install QR
                    </button>
                    <button
                      type="button"
                      onClick={handleSwitchProfile}
                      className="w-full flex items-center gap-2 px-3 py-2.5 rounded-lg text-xs text-amber-300 hover:bg-amber-950/40 transition-colors"
                      title="Keep this account saved for 1-click login"
                    >
                      <ArrowLeftRight className="w-3.5 h-3.5 shrink-0" /> Switch Profile (Keep Saved)
                    </button>
                    <button
                      type="button"
                      onClick={handleLogout}
                      className="w-full flex items-center gap-2 px-3 py-2.5 rounded-lg text-xs text-rose-400 hover:bg-rose-950/40 transition-colors"
                      title="Revoke session token — password required next login"
                    >
                      <LogOut className="w-3.5 h-3.5 shrink-0" /> Sign Out &amp; Revoke Session
                    </button>
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="flex items-center gap-1.5 sm:gap-2">
              <Link
                to="/login"
                className="px-2.5 sm:px-3.5 py-1.5 rounded-lg text-xs font-semibold text-slate-300 hover:text-white transition-colors"
              >
                Log In
              </Link>
              <Link
                to="/register"
                className="px-3 sm:px-4 py-1.5 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 font-bold text-xs shadow-[0_0_15px_rgba(0,240,255,0.3)] hover:from-cyan-400 hover:to-blue-500 transition-all font-hud tracking-wider"
              >
                AWAKEN
              </Link>
            </div>
          )}
        </div>
      </div>
      <MobileDrawer
        isOpen={showMobileDrawer}
        onClose={() => setShowMobileDrawer(false)}
        onOpenQR={() => setShowInstallQR(true)}
      />
      <InstallAppModal isOpen={showInstallQR} onClose={() => setShowInstallQR(false)} />
    </header>
  );
};
