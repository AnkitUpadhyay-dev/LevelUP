import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Smartphone, Download, Sparkles, Share, MoreVertical,
  CheckCircle2, ArrowRight, ShieldCheck
} from 'lucide-react';

export const InstallPage: React.FC = () => {
  const [deferredPrompt, setDeferredPrompt] = useState<any>(null);
  const [installed, setInstalled] = useState(false);

  const apkUrl =
    ((import.meta as any).env?.VITE_ANDROID_APK_URL as string | undefined) ||
    'https://github.com/AnkitUpadhyay-dev/LevelUP/releases/latest/download/levelup.apk';
  const isIOS =
    typeof navigator !== 'undefined' &&
    /iPad|iPhone|iPod/.test(navigator.userAgent) &&
    !(window as any).MSStream;
  const isStandalone =
    typeof window !== 'undefined' &&
    (window.matchMedia?.('(display-mode: standalone)').matches ||
      (window.navigator as any).standalone === true);

  useEffect(() => {
    const onPrompt = (e: any) => {
      e.preventDefault();
      setDeferredPrompt(e);
    };
    const onInstalled = () => {
      setInstalled(true);
      setDeferredPrompt(null);
    };
    window.addEventListener('beforeinstallprompt', onPrompt);
    window.addEventListener('appinstalled', onInstalled);
    return () => {
      window.removeEventListener('beforeinstallprompt', onPrompt);
      window.removeEventListener('appinstalled', onInstalled);
    };
  }, []);

  const handleInstallClick = async () => {
    if (!deferredPrompt) return;
    deferredPrompt.prompt();
    const { outcome } = await deferredPrompt.userChoice;
    if (outcome === 'accepted') {
      setInstalled(true);
      setDeferredPrompt(null);
    }
  };

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-[#0B0F19] border border-cyan-500/40 rounded-2xl p-6 sm:p-8 shadow-[0_0_45px_rgba(0,240,255,0.15)] space-y-6">
        {/* Brand Header */}
        <div className="text-center space-y-2">
          <div className="w-16 h-16 mx-auto rounded-2xl bg-gradient-to-br from-cyan-400 to-blue-600 flex items-center justify-center shadow-[0_0_25px_rgba(0,240,255,0.4)]">
            <Sparkles className="w-8 h-8 text-slate-950 fill-slate-950" />
          </div>
          <h1 className="text-2xl font-extrabold font-hud uppercase tracking-wider text-white">
            Install LevelUP
          </h1>
          <p className="text-xs font-mono text-slate-400">
            REAL-LIFE LEVELING SYSTEM · MOBILE APP
          </p>
        </div>

        {/* Status / One-Tap Install */}
        {isStandalone || installed ? (
          <div className="p-4 rounded-xl bg-emerald-950/60 border border-emerald-500/40 text-emerald-200 text-xs font-mono flex items-center gap-2.5">
            <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
            <span>LevelUP is installed on this device! Launch it below.</span>
          </div>
        ) : deferredPrompt ? (
          <button
            type="button"
            onClick={handleInstallClick}
            className="w-full py-3.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold font-hud uppercase tracking-wider text-sm shadow-[0_0_25px_rgba(0,240,255,0.35)] flex items-center justify-center gap-2 transition-all"
          >
            <Download className="w-4 h-4" /> Install App to Home Screen
          </button>
        ) : null}

        {/* Platform Instructions */}
        <div className="space-y-3">
          {!isIOS ? (
            <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 space-y-2">
              <div className="flex items-center gap-2 text-cyan-300 font-bold text-xs font-hud uppercase">
                <Smartphone className="w-4 h-4" /> Android (Chrome / Edge)
              </div>
              <ol className="text-xs text-slate-300 space-y-1.5 list-decimal list-inside leading-relaxed">
                <li>
                  Tap the <MoreVertical className="w-3.5 h-3.5 inline text-cyan-400" /> menu in the top-right corner of Chrome.
                </li>
                <li>
                  Select <strong>Add to Home screen</strong> or <strong>Install app</strong>.
                </li>
                <li>
                  Confirm <strong>Install</strong> to run LevelUP full-screen like a native app.
                </li>
              </ol>
            </div>
          ) : (
            <div className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 space-y-2">
              <div className="flex items-center gap-2 text-cyan-300 font-bold text-xs font-hud uppercase">
                <Smartphone className="w-4 h-4" /> iPhone / iPad (Safari)
              </div>
              <ol className="text-xs text-slate-300 space-y-1.5 list-decimal list-inside leading-relaxed">
                <li>
                  Tap the <Share className="w-3.5 h-3.5 inline text-cyan-400" /> <strong>Share</strong> button at the bottom of Safari.
                </li>
                <li>
                  Scroll down and tap <strong>Add to Home Screen</strong>.
                </li>
                <li>
                  Tap <strong>Add</strong> in the top-right corner.
                </li>
              </ol>
            </div>
          )}

          {apkUrl && (
            <a
              href={apkUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="w-full py-3 rounded-xl bg-slate-900 hover:bg-slate-800 border border-cyan-500/40 text-cyan-300 font-mono font-bold text-xs flex items-center justify-center gap-2 transition-colors"
            >
              <Download className="w-4 h-4" /> Download Native Android APK
            </a>
          )}
        </div>

        {/* Security Note & Launch */}
        <div className="pt-2 border-t border-slate-800 space-y-3">
          <div className="flex items-center justify-center gap-1.5 text-[11px] font-mono text-slate-500">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
            <span>Synced automatically with your LevelUP cloud account</span>
          </div>
          <Link
            to="/"
            className="w-full py-3 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-bold text-xs font-mono uppercase tracking-wider flex items-center justify-center gap-2 transition-colors"
          >
            Open LevelUP in Browser <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>
    </div>
  );
};
