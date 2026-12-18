import React from 'react';
import { WifiOff, CloudLightning, ArrowUpCircle } from 'lucide-react';
import { useNetworkStore } from '../../store/networkStore';

export const NetworkStatusBanner: React.FC = () => {
  const { isOnline, isServerWaking, updateRequired, latestVersion, updateUrl } = useNetworkStore();

  if (!isOnline) {
    return (
      <div className="bg-rose-950/90 border-b border-rose-500/40 px-4 py-2 text-xs font-mono text-rose-200 flex items-center justify-center gap-2 z-50">
        <WifiOff className="w-3.5 h-3.5 text-rose-400 shrink-0" />
        <span>You are offline. Changes cannot be synced until your connection returns.</span>
      </div>
    );
  }

  if (updateRequired) {
    return (
      <div className="bg-amber-950/90 border-b border-amber-500/40 px-4 py-2 text-xs font-mono text-amber-200 flex items-center justify-center gap-3 z-50">
        <ArrowUpCircle className="w-3.5 h-3.5 text-amber-400 shrink-0" />
        <span>Update required (v{latestVersion}). Please update LevelUP to continue smoothly.</span>
        {updateUrl && (
          <a
            href={updateUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="px-2.5 py-0.5 rounded bg-amber-400 text-slate-950 font-bold hover:bg-amber-300 transition-colors"
          >
            Update
          </a>
        )}
      </div>
    );
  }

  if (isServerWaking) {
    return (
      <div className="bg-cyan-950/90 border-b border-cyan-500/40 px-4 py-2 text-xs font-mono text-cyan-200 flex items-center justify-center gap-2 z-50">
        <CloudLightning className="w-3.5 h-3.5 text-cyan-400 animate-pulse shrink-0" />
        <span>Waking up cloud server... Free-tier cold starts can take 30–60 seconds on first request.</span>
      </div>
    );
  }

  return null;
};
