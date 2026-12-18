import { create } from 'zustand';

interface NetworkState {
  isOnline: boolean;
  isServerWaking: boolean;
  updateRequired: boolean;
  latestVersion: string | null;
  updateUrl: string | null;

  setOnline: (online: boolean) => void;
  setServerWaking: (waking: boolean) => void;
  setUpdateInfo: (info: { force_update: boolean; latest_version: string; update_url: string }) => void;
}

export const useNetworkStore = create<NetworkState>((set) => ({
  isOnline: typeof navigator !== 'undefined' ? navigator.onLine : true,
  isServerWaking: false,
  updateRequired: false,
  latestVersion: null,
  updateUrl: null,

  setOnline: (online) => set({ isOnline: online }),
  setServerWaking: (waking) => set({ isServerWaking: waking }),
  setUpdateInfo: (info) =>
    set({
      updateRequired: info.force_update,
      latestVersion: info.latest_version,
      updateUrl: info.update_url,
    }),
}));

if (typeof window !== 'undefined') {
  window.addEventListener('online', () => useNetworkStore.getState().setOnline(true));
  window.addEventListener('offline', () => useNetworkStore.getState().setOnline(false));
}
