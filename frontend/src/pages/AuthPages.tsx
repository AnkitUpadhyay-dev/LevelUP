import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Sparkles, ArrowRight, Lock, Mail, User as UserIcon, Trash2, QrCode } from 'lucide-react';
import { useAuthStore } from '../store/authStore';
import { sounds } from '../utils/sound';
import { capitalizeFirstLetter } from '../utils/text';
import { InstallAppModal } from '../components/common/InstallAppModal';

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const { login, savedAccounts, switchAccount, removeSavedAccount } = useAuthStore();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [forceManualLogin, setForceManualLogin] = useState(false);
  const [showInstallQR, setShowInstallQR] = useState(false);

  const showSavedProfiles = savedAccounts.length > 0 && !forceManualLogin;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      sounds.playStartQuest();
      await login(email, password);
      navigate('/');
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      if (Array.isArray(detail)) {
        setError(detail.map((d: any) => d.msg || d).join(', '));
      } else if (typeof detail === 'string') {
        setError(detail);
      } else {
        setError(err?.message || 'Authentication failed. Please verify the backend server is running.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleQuickSwitch = async (accountEmail: string) => {
    setError('');
    setLoading(true);
    try {
      sounds.playStartQuest();
      await switchAccount(accountEmail);
      navigate('/');
    } catch (err: any) {
      setEmail(accountEmail);
      setForceManualLogin(true);
      if (err?.message === 'SIGNED_OUT') {
        setError(`You signed out of ${accountEmail}. Enter your password to sign back in.`);
      } else if (err?.response?.status === 401 || err?.response?.status === 403) {
        setError(`Session expired for ${accountEmail}. Please enter your password to log in again.`);
      } else {
        setError(`Could not reach the server for ${accountEmail}. Check your internet connection or try again.`);
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[85vh] flex items-center justify-center p-4">
      <motion.div
        initial={{ scale: 0.95, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        className="w-full max-w-md bg-[#0B0F19]/90 border border-cyan-500/40 rounded-2xl p-6 sm:p-8 backdrop-blur-xl shadow-[0_0_40px_rgba(0,240,255,0.15)] space-y-6"
      >
        <div className="text-center space-y-2">
          <div className="w-14 h-14 mx-auto rounded-2xl bg-cyan-950 border border-cyan-400 flex items-center justify-center shadow-[0_0_20px_rgba(0,240,255,0.4)]">
            <Sparkles className="w-7 h-7 text-cyan-300" />
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold font-hud tracking-wider text-white uppercase">
            Hunter Access Login
          </h1>
          <p className="text-xs text-slate-400 font-mono">
            CONNECT TO THE REAL-LIFE LEVELING SYSTEM
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-950/60 border border-rose-500/40 text-rose-300 text-xs font-mono">
            {error}
          </div>
        )}

        {/* Saved Accounts Quick Access */}
        {showSavedProfiles ? (
          <div className="space-y-4">
            <div className="text-xs font-mono text-slate-400 uppercase flex items-center justify-between">
              <span>Saved Hunter Profiles</span>
              <span className="text-[10px] text-cyan-400">QUICK ACCESS</span>
            </div>
            <div className="space-y-2">
              {savedAccounts.map((acc) => {
                const hasActiveSession = Boolean(acc.token || acc.refreshToken);
                return (
                <div
                  key={acc.email}
                  className="flex items-center justify-between p-3 rounded-xl bg-slate-900/90 border border-slate-800 hover:border-cyan-500/60 transition-all group cursor-pointer"
                  onClick={() => handleQuickSwitch(acc.email)}
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-10 h-10 rounded-xl bg-cyan-950 border border-cyan-500/40 flex items-center justify-center font-bold text-cyan-300 text-sm shrink-0">
                      {acc.rank || 'E'}
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-white group-hover:text-cyan-300 transition-colors truncate">
                          {acc.name}
                        </span>
                        <span
                          className={`text-[9px] font-mono px-1.5 py-0.5 rounded shrink-0 ${
                            hasActiveSession
                              ? 'bg-emerald-950/70 border border-emerald-500/40 text-emerald-300'
                              : 'bg-slate-800 border border-slate-700 text-slate-400'
                          }`}
                        >
                          {hasActiveSession ? '1-CLICK' : 'PASSWORD'}
                        </span>
                      </div>
                      <div className="text-xs font-mono text-slate-400 truncate">
                        {acc.email} · Lv.{acc.level || 1}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      type="button"
                      title="Remove from device"
                      onClick={(e) => {
                        e.stopPropagation();
                        removeSavedAccount(acc.email);
                      }}
                      className="p-1.5 text-slate-500 hover:text-rose-400 hover:bg-rose-950/30 rounded-lg transition-colors"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                    <ArrowRight className="w-4 h-4 text-cyan-400 opacity-60 group-hover:opacity-100 group-hover:translate-x-0.5 transition-all" />
                  </div>
                </div>
                );
              })}
            </div>

            <button
              type="button"
              onClick={() => setForceManualLogin(true)}
              className="w-full py-2.5 rounded-xl border border-dashed border-slate-700 hover:border-cyan-500/60 text-slate-300 hover:text-cyan-300 text-xs font-mono transition-all flex items-center justify-center gap-2"
            >
              <UserIcon className="w-3.5 h-3.5" />
              Use Another Hunter Account
            </button>
          </div>
        ) : (
          <form onSubmit={handleSubmit} method="post" autoComplete="on" className="space-y-4">
            {savedAccounts.length > 0 && (
              <div className="flex justify-end">
                <button
                  type="button"
                  onClick={() => setForceManualLogin(false)}
                  className="text-[11px] font-mono text-cyan-400 hover:underline flex items-center gap-1"
                >
                  ← Back to Saved Profiles
                </button>
              </div>
            )}
            <div>
              <label htmlFor="login-email" className="block text-xs font-mono text-slate-400 uppercase mb-1.5">
                Email Identifier
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="login-email"
                  name="email"
                  type="email"
                  inputMode="email"
                  autoComplete="username"
                  autoCapitalize="none"
                  autoCorrect="off"
                  spellCheck={false}
                  required
                  placeholder="hunter@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl pl-10 pr-4 py-2.5 text-xs text-white focus:outline-none focus:border-cyan-400"
                />
              </div>
            </div>

            <div>
              <label htmlFor="login-password" className="block text-xs font-mono text-slate-400 uppercase mb-1.5">
                Security Cipher
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="login-password"
                  name="password"
                  type="password"
                  autoComplete="current-password"
                  required
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl pl-10 pr-4 py-2.5 text-xs text-white focus:outline-none focus:border-cyan-400"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 text-slate-950 font-bold font-hud uppercase tracking-wider text-base shadow-[0_0_25px_rgba(0,240,255,0.3)] transition-all flex items-center justify-center gap-2"
            >
              {loading ? 'AUTHENTICATING...' : 'ACCESS SYSTEM'}
            </button>
          </form>
        )}

        <div className="text-center pt-2 text-xs text-slate-400 space-y-2">
          <div>
            Unawakened Hunter?{' '}
            <Link to="/register" className="text-cyan-400 font-bold hover:underline">
              Initiate Awakening Registration
            </Link>
          </div>
          <button
            type="button"
            onClick={() => setShowInstallQR(true)}
            className="inline-flex items-center gap-1.5 text-[11px] font-mono text-slate-400 hover:text-cyan-300 transition-colors"
          >
            <QrCode className="w-3.5 h-3.5" /> Install Mobile App via QR
          </button>
        </div>
      </motion.div>
      <InstallAppModal isOpen={showInstallQR} onClose={() => setShowInstallQR(false)} />
    </div>
  );
};

export const RegisterPage: React.FC = () => {
  const navigate = useNavigate();
  const { register } = useAuthStore();

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [registered, setRegistered] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      sounds.playAwakeningGlitch();
      await register(email, password, name);
      setRegistered(email);
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      if (Array.isArray(detail)) {
        setError(detail.map((d: any) => d.msg || d).join(', '));
      } else if (typeof detail === 'string') {
        setError(detail);
      } else {
        setError(err?.message || 'Registration failed. Please check your details and try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  // Post-registration: email confirmation screen
  if (registered) {
    return (
      <div className="min-h-[85vh] flex items-center justify-center p-4">
        <motion.div
          initial={{ scale: 0.95, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          className="w-full max-w-md bg-[#0B0F19]/90 border border-cyan-500/40 rounded-2xl p-8 text-center space-y-5 shadow-[0_0_40px_rgba(0,240,255,0.12)]"
        >
          <div className="w-16 h-16 mx-auto rounded-2xl bg-cyan-950 border border-cyan-400/60 flex items-center justify-center shadow-[0_0_20px_rgba(0,240,255,0.25)]">
            <span className="text-3xl">✉️</span>
          </div>
          <div>
            <h2 className="text-xl font-bold text-white mb-2">Account Created! ✨</h2>
            <p className="text-slate-400 text-sm leading-relaxed">
              We sent a verification link to{' '}
              <strong className="text-cyan-300">{registered}</strong>.
              Click it to verify your account.
            </p>
          </div>
          <div className="p-3 rounded-xl bg-slate-900 border border-slate-800 text-xs text-slate-400 text-left leading-relaxed">
            <strong className="text-slate-300">Didn't receive it?</strong> Check your spam folder.
            Verification is optional for now — you can continue using the app without it.
          </div>
          <button
            onClick={() => navigate('/onboarding')}
            className="w-full py-3 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 font-bold text-sm uppercase tracking-wider flex items-center justify-center gap-2"
          >
            Continue to Setup <ArrowRight className="w-4 h-4" />
          </button>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="min-h-[85vh] flex items-center justify-center p-4">
      <motion.div
        initial={{ scale: 0.95, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        className="w-full max-w-md bg-[#0B0F19]/90 border border-purple-500/40 rounded-2xl p-6 sm:p-8 backdrop-blur-xl shadow-[0_0_40px_rgba(168,85,247,0.15)] space-y-6"
      >
        <div className="text-center space-y-2">
          <div className="w-14 h-14 mx-auto rounded-2xl bg-purple-950 border border-purple-400 flex items-center justify-center shadow-[0_0_20px_rgba(168,85,247,0.4)]">
            <Sparkles className="w-7 h-7 text-purple-300" />
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold font-hud tracking-wider text-white uppercase">
            Hunter Awakening
          </h1>
          <p className="text-xs text-slate-400 font-mono">
            CREATE YOUR SYSTEM PROGRESSION PROFILE
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-950/60 border border-rose-500/40 text-rose-300 text-xs font-mono">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} method="post" autoComplete="on" className="space-y-4">
          <div>
            <label htmlFor="register-name" className="block text-xs font-mono text-slate-400 uppercase mb-1.5">
              Hunter Name
            </label>
            <div className="relative">
              <UserIcon className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                id="register-name"
                name="name"
                type="text"
                autoComplete="name"
                required
                autoCapitalize="words"
                placeholder="Alex Hunter"
                value={name}
                onChange={(e) => setName(capitalizeFirstLetter(e.target.value))}
                className="w-full bg-slate-900 border border-slate-700 rounded-xl pl-10 pr-4 py-2.5 text-xs text-white focus:outline-none focus:border-purple-400"
              />
            </div>
          </div>

          <div>
            <label htmlFor="register-email" className="block text-xs font-mono text-slate-400 uppercase mb-1.5">
              Email Identifier
            </label>
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                id="register-email"
                name="email"
                type="email"
                inputMode="email"
                autoComplete="email"
                autoCapitalize="none"
                autoCorrect="off"
                spellCheck={false}
                required
                placeholder="hunter@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-xl pl-10 pr-4 py-2.5 text-xs text-white focus:outline-none focus:border-purple-400"
              />
            </div>
          </div>

          <div>
            <label htmlFor="register-password" className="block text-xs font-mono text-slate-400 uppercase mb-1.5">
              Security Cipher
            </label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                id="register-password"
                name="password"
                type="password"
                autoComplete="new-password"
                required
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-xl pl-10 pr-4 py-2.5 text-xs text-white focus:outline-none focus:border-purple-400"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3.5 rounded-xl bg-gradient-to-r from-purple-500 to-cyan-500 hover:from-purple-400 text-slate-950 font-bold font-hud uppercase tracking-wider text-base shadow-[0_0_25px_rgba(168,85,247,0.3)] transition-all flex items-center justify-center gap-2"
          >
            {loading ? 'INITIALIZING AWAKENING...' : 'COMMENCE AWAKENING'}
          </button>
        </form>

        <div className="text-center pt-2 text-xs text-slate-400">
          Already Awakened?{' '}
          <Link to="/login" className="text-purple-400 font-bold hover:underline">
            Log In to System
          </Link>
        </div>
      </motion.div>
    </div>
  );
};
