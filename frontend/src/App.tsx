import React, { useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate, Outlet, Link } from 'react-router-dom';
import { useAuthStore } from './store/authStore';
import { useNetworkStore } from './store/networkStore';
import { api } from './services/api';
import { Navbar } from './components/common/Navbar';
import { Sidebar } from './components/common/Sidebar';
import { MobileBottomNav } from './components/common/MobileNav';
import { RewardAcquiredModal } from './components/common/RewardAcquiredModal';
import { NetworkStatusBanner } from './components/common/NetworkStatusBanner';

// Pages
import { DashboardPage } from './pages/DashboardPage';
import { QuestsPage } from './pages/QuestsPage';
import { QuestSessionPage } from './pages/QuestSessionPage';
import { SchedulePage } from './pages/SchedulePage';
import { ProgressionPage } from './pages/ProgressionPage';
import { HabitsWorkoutsPage } from './pages/HabitsWorkoutsPage';
import { AICoachPage } from './pages/AICoachPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { SettingsPage } from './pages/SettingsPage';
import { OnboardingPage } from './pages/OnboardingPage';
import { LoginPage, RegisterPage } from './pages/AuthPages';
import { PrivacyPolicyPage } from './pages/PrivacyPolicyPage';
import { InstallPage } from './pages/InstallPage';

// Verify Email Page (inline)
const VerifyEmailPage: React.FC = () => {
  const [status, setStatus] = React.useState<'loading' | 'success' | 'error'>('loading');
  const [message, setMessage] = React.useState('');

  React.useEffect(() => {
    const token = new URLSearchParams(window.location.search).get('token');
    if (!token) { setStatus('error'); setMessage('No verification token found in the link.'); return; }
    api.auth.verifyEmail(token)
      .then((data) => {
        if (data?.message) { setStatus('success'); setMessage(data.message); }
        else { setStatus('error'); setMessage(data?.detail || 'Verification failed.'); }
      })
      .catch((err) => {
        setStatus('error');
        setMessage(err?.response?.data?.detail || 'Could not reach the server. Try again later.');
      });
  }, []);

  return (
    <div className="min-h-screen bg-[#070B14] flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-[#0B0F19] border border-cyan-500/30 rounded-2xl p-8 text-center space-y-4">
        <div className="text-4xl">{status === 'loading' ? '⏳' : status === 'success' ? '✅' : '❌'}</div>
        <h2 className="text-lg font-bold text-white">
          {status === 'loading' ? 'Verifying...' : status === 'success' ? 'Email Verified!' : 'Verification Failed'}
        </h2>
        <p className="text-slate-400 text-sm">{message}</p>
        {status !== 'loading' && (
          <Link to="/login" className="inline-block mt-2 px-6 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 font-bold text-sm">
            {status === 'success' ? 'Go to Login →' : 'Back to Login'}
          </Link>
        )}
      </div>
    </div>
  );
};

// Protected Layout with Navigation
const AppLayout: React.FC = () => {
  const { user, isAuthenticated, isLoading } = useAuthStore();
  const [slowWait, setSlowWait] = React.useState(false);

  React.useEffect(() => {
    if (!isLoading) {
      setSlowWait(false);
      return;
    }
    const timer = setTimeout(() => setSlowWait(true), 4000);
    return () => clearTimeout(timer);
  }, [isLoading]);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#070B14] flex flex-col items-center justify-center text-cyan-400 font-mono text-xs gap-2 p-4 text-center">
        <div className="animate-pulse">Loading LevelUP...</div>
        {slowWait && (
          <p className="text-slate-400 text-[11px] max-w-xs">
            Waking up cloud server... Free-tier cold starts can take up to 60 seconds.
          </p>
        )}
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (user && !user.is_onboarded) {
    return <Navigate to="/onboarding" replace />;
  }

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 flex flex-col overflow-x-hidden">
      <Navbar />
      <div className="flex flex-1 min-w-0">
        <Sidebar />
        <main className="flex-1 min-w-0 p-3.5 sm:p-6 lg:p-8 pb-24 lg:pb-8 overflow-y-auto max-w-7xl">
          <Outlet />
        </main>
      </div>
      <MobileBottomNav />
      <RewardAcquiredModal />
    </div>
  );
};

export const App: React.FC = () => {
  const { checkAuth } = useAuthStore();
  const { setUpdateInfo } = useNetworkStore();

  useEffect(() => {
    checkAuth();
    api.app.checkVersion()
      .then((info) => {
        if (info) setUpdateInfo(info);
      })
      .catch(() => {});
  }, []);

  return (
    <BrowserRouter>
      <NetworkStatusBanner />
      <Routes>
        {/* Public Auth & Legal Routes */}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/verify-email" element={<VerifyEmailPage />} />
        <Route path="/privacy-policy" element={<PrivacyPolicyPage />} />
        <Route path="/install" element={<InstallPage />} />

        {/* Onboarding / Awakening Route */}
        <Route path="/onboarding" element={<OnboardingPage />} />

        {/* Protected In-Game Routes */}
        <Route element={<AppLayout />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/quests" element={<QuestsPage />} />
          <Route path="/session" element={<QuestSessionPage />} />
          <Route path="/schedule" element={<SchedulePage />} />
          <Route path="/progression" element={<ProgressionPage />} />
          <Route path="/habits-workouts" element={<HabitsWorkoutsPage />} />
          <Route path="/coach" element={<AICoachPage />} />
          <Route path="/analytics" element={<Navigate to="/progression" replace />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>

        {/* Fallback */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
};

export default App;
