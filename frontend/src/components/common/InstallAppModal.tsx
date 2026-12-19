import React, { useState, useMemo, useRef } from 'react';
import { QrCode, Smartphone, X, Copy, Check, Download, ExternalLink, AlertTriangle } from 'lucide-react';
import { QRCodeSVG } from 'qrcode.react';

interface InstallAppModalProps {
  isOpen: boolean;
  onClose: () => void;
}

declare const __DEV_LAN_URL__: string | undefined;

function getDefaultInstallOrigin(): string {
  if (typeof window === 'undefined') return '';
  const { origin, hostname } = window.location;
  const isLocalhost = hostname === 'localhost' || hostname === '127.0.0.1';
  if (isLocalhost && typeof __DEV_LAN_URL__ === 'string' && __DEV_LAN_URL__) {
    return __DEV_LAN_URL__;
  }
  return origin;
}

export const InstallAppModal: React.FC<InstallAppModalProps> = ({ isOpen, onClose }) => {
  const defaultOrigin = useMemo(() => getDefaultInstallOrigin(), []);
  const envApkUrl =
    ((import.meta as any).env?.VITE_ANDROID_APK_URL as string | undefined) ||
    'https://github.com/AnkitUpadhyay-dev/LevelUP/releases/latest/download/levelup.apk';

  const [mode, setMode] = useState<'pwa' | 'apk'>('pwa');
  const [customOrigin, setCustomOrigin] = useState(defaultOrigin);
  const [apkUrl, setApkUrl] = useState(envApkUrl);
  const [copied, setCopied] = useState(false);
  const qrWrapRef = useRef<HTMLDivElement>(null);

  if (!isOpen) return null;

  const cleanOrigin = customOrigin.trim().replace(/\/+$/, '');
  const qrValue = mode === 'pwa' ? `${cleanOrigin}/install` : apkUrl.trim();
  const isLocalOnly =
    mode === 'pwa' &&
    (cleanOrigin.includes('://localhost') || cleanOrigin.includes('://127.0.0.1'));

  const handleCopy = async () => {
    if (!qrValue) return;
    try {
      await navigator.clipboard.writeText(qrValue);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Clipboard API unavailable
    }
  };

  const handleDownloadQR = () => {
    const svg = qrWrapRef.current?.querySelector('svg');
    if (!svg) return;
    const serializer = new XMLSerializer();
    const svgStr = serializer.serializeToString(svg);
    const blob = new Blob([svgStr], { type: 'image/svg+xml;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `levelup-install-${mode}-qr.svg`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  return (
    <div
      className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4 z-50"
      onClick={onClose}
    >
      <div
        className="max-w-md w-full bg-[#0B0F19] border border-cyan-500/40 rounded-2xl p-6 shadow-[0_0_40px_rgba(0,240,255,0.18)] space-y-5"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-cyan-950 border border-cyan-500/40 flex items-center justify-center">
              <QrCode className="w-5 h-5 text-cyan-400" />
            </div>
            <div>
              <h2 className="text-base font-bold font-hud uppercase tracking-wider text-white">
                Install on Mobile
              </h2>
              <p className="text-[11px] font-mono text-slate-400">
                Scan QR with your phone camera
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-slate-400 hover:text-white transition-colors"
            aria-label="Close modal"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Mode Switcher */}
        <div className="grid grid-cols-2 gap-2 p-1 rounded-xl bg-slate-900 border border-slate-800">
          <button
            type="button"
            onClick={() => setMode('pwa')}
            className={`py-2 rounded-lg text-xs font-mono font-bold transition-colors ${
              mode === 'pwa'
                ? 'bg-cyan-500 text-slate-950'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            Mobile App (PWA)
          </button>
          <button
            type="button"
            onClick={() => setMode('apk')}
            className={`py-2 rounded-lg text-xs font-mono font-bold transition-colors ${
              mode === 'apk'
                ? 'bg-cyan-500 text-slate-950'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            Android APK Link
          </button>
        </div>

        {/* QR Display */}
        <div className="flex flex-col items-center justify-center space-y-3">
          {qrValue ? (
            <div
              ref={qrWrapRef}
              className="p-4 rounded-2xl bg-white shadow-lg border-4 border-cyan-500/30"
            >
              <QRCodeSVG
                value={qrValue}
                size={208}
                level="M"
                bgColor="#FFFFFF"
                fgColor="#070B14"
              />
            </div>
          ) : (
            <div className="w-[240px] h-[240px] rounded-2xl bg-slate-900 border border-dashed border-slate-700 flex flex-col items-center justify-center p-5 text-center space-y-2">
              <Smartphone className="w-8 h-8 text-slate-500" />
              <p className="text-xs text-slate-400">
                Paste your hosted APK download URL (e.g. GitHub Releases or Google Drive) below to generate its QR code.
              </p>
            </div>
          )}

          {isLocalOnly && (
            <div className="w-full p-2.5 rounded-xl bg-amber-950/50 border border-amber-500/40 text-amber-200 text-[11px] flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
              <span>
                Phones cannot open <code>localhost</code>. Replace it below with your laptop&apos;s Wi-Fi IP (e.g. <code>http://192.168.1.10:5173</code>) or your deployed Vercel/Render URL.
              </span>
            </div>
          )}
        </div>

        {/* Editable Target URL */}
        <div className="space-y-1.5">
          <label className="block text-[10px] font-mono uppercase text-slate-400">
            {mode === 'pwa' ? 'Frontend App URL' : 'APK / Store Download URL'}
          </label>
          <div className="flex gap-2">
            <input
              type="url"
              value={mode === 'pwa' ? customOrigin : apkUrl}
              onChange={(e) =>
                mode === 'pwa'
                  ? setCustomOrigin(e.target.value)
                  : setApkUrl(e.target.value)
              }
              placeholder={
                mode === 'pwa'
                  ? 'https://your-levelup-app.vercel.app'
                  : 'https://github.com/.../releases/latest/download/levelup.apk'
              }
              className="flex-1 bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white font-mono focus:outline-none focus:border-cyan-400"
            />
            <button
              type="button"
              onClick={handleCopy}
              disabled={!qrValue}
              className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-mono disabled:opacity-40 flex items-center gap-1"
              title="Copy link"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            </button>
          </div>
        </div>

        {/* Footer Actions & Steps */}
        <div className="pt-2 border-t border-slate-800 flex items-center justify-between gap-2 text-[11px] text-slate-400">
          <a
            href="/install"
            target="_blank"
            rel="noopener noreferrer"
            className="text-cyan-400 hover:text-cyan-300 font-mono flex items-center gap-1"
          >
            Preview Install Page <ExternalLink className="w-3 h-3" />
          </a>
          <button
            type="button"
            onClick={handleDownloadQR}
            disabled={!qrValue}
            className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 border border-slate-700 text-cyan-300 font-mono text-xs disabled:opacity-40 flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" /> Save QR
          </button>
        </div>
      </div>
    </div>
  );
};
