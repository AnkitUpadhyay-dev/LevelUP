import { create } from 'zustand';
import { User, Profile } from '../types';
import { api } from '../services/api';
import {
  AUTH_STORAGE_KEYS,
  hydrateAuthStorage,
  getAuthItem,
  setAuthItem,
  removeAuthItem,
} from '../utils/storage';

export interface SavedAccount {
  id: number;
  email: string;
  name: string;
  token: string;
  refreshToken?: string;
  avatar_url?: string;
  level?: number;
  rank?: string;
  lastActive: number;
}

const getSavedAccounts = (): SavedAccount[] => {
  try {
    const raw = getAuthItem(AUTH_STORAGE_KEYS.SAVED_ACCOUNTS);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
};

const persistSavedAccounts = (accounts: SavedAccount[]) => {
  try {
    setAuthItem(AUTH_STORAGE_KEYS.SAVED_ACCOUNTS, JSON.stringify(accounts));
  } catch (e) {
    console.error('Failed to save accounts registry', e);
  }
};

const upsertAccount = (user: User, token: string, refreshToken?: string) => {
  const accounts = getSavedAccounts();
  const existingIdx = accounts.findIndex((a) => a.email.toLowerCase() === user.email.toLowerCase());
  const existingRefresh = existingIdx >= 0 ? accounts[existingIdx].refreshToken : undefined;
  const entry: SavedAccount = {
    id: user.id,
    email: user.email,
    name: user.name,
    token,
    refreshToken: refreshToken ?? existingRefresh,
    avatar_url: user.profile?.avatar_url,
    level: user.profile?.level || 1,
    rank: user.profile?.rank || 'E',
    lastActive: Date.now(),
  };

  if (existingIdx >= 0) {
    accounts[existingIdx] = entry;
  } else {
    accounts.unshift(entry);
  }
  persistSavedAccounts(accounts);
  return accounts;
};

const clearSavedAccountTokens = (email: string) => {
  const accounts = getSavedAccounts().map((a) =>
    a.email.toLowerCase() === email.toLowerCase()
      ? { ...a, token: '', refreshToken: undefined }
      : a
  );
  persistSavedAccounts(accounts);
  return accounts;
};

const isAuthError = (err: any): boolean => {
  const status = err?.response?.status;
  return status === 401 || status === 403;
};

interface AuthState {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  savedAccounts: SavedAccount[];

  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name: string) => Promise<void>;
  switchProfile: () => void;
  logout: () => void;
  deleteAccount: (password: string) => Promise<void>;
  switchAccount: (email: string) => Promise<void>;
  removeSavedAccount: (email: string) => void;
  checkAuth: () => Promise<void>;
  setUser: (user: User | null) => void;
  updateProfileState: (profile: Partial<Profile>) => void;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  token: getAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN),
  isLoading: true,
  isAuthenticated: !!getAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN),
  savedAccounts: getSavedAccounts(),

  login: async (email, password) => {
    set({ isLoading: true });
    try {
      const data = await api.auth.login(email, password);
      setAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN, data.access_token);
      if (data.refresh_token) {
        setAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN, data.refresh_token);
      } else {
        removeAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);
      }
      const updatedAccounts = upsertAccount(data.user, data.access_token, data.refresh_token);
      set({
        user: data.user,
        token: data.access_token,
        savedAccounts: updatedAccounts,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (err) {
      set({ isLoading: false });
      throw err;
    }
  },

  register: async (email, password, name) => {
    set({ isLoading: true });
    try {
      const data = await api.auth.register(email, password, name);
      setAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN, data.access_token);
      if (data.refresh_token) {
        setAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN, data.refresh_token);
      } else {
        removeAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);
      }
      const updatedAccounts = upsertAccount(data.user, data.access_token, data.refresh_token);
      set({
        user: data.user,
        token: data.access_token,
        savedAccounts: updatedAccounts,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (err) {
      set({ isLoading: false });
      throw err;
    }
  },

  /**
   * Leave the active profile WITHOUT revoking its server refresh token so the user
   * can return via 1-Click Login for up to 30 days on this device.
   */
  switchProfile: () => {
    const { user, token } = get();
    const activeRefresh = getAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN) || undefined;
    let updatedAccounts = getSavedAccounts();
    if (user && (token || activeRefresh)) {
      updatedAccounts = upsertAccount(
        user,
        token || getAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN) || '',
        activeRefresh
      );
    }
    removeAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN);
    removeAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);
    set({
      user: null,
      token: null,
      savedAccounts: updatedAccounts,
      isAuthenticated: false,
      isLoading: false,
    });
  },

  /**
   * Full sign-out: revokes this device's refresh token on the server and clears
   * stored tokens from the saved account card while keeping name/email remembered.
   */
  logout: () => {
    const currentEmail = get().user?.email;
    const refreshToken = getAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);
    if (getAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN)) {
      api.auth.logout(refreshToken).catch(() => {});
    }
    let updatedAccounts = getSavedAccounts();
    if (currentEmail) {
      updatedAccounts = clearSavedAccountTokens(currentEmail);
    }
    removeAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN);
    removeAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);
    set({
      user: null,
      token: null,
      savedAccounts: updatedAccounts,
      isAuthenticated: false,
      isLoading: false,
    });
  },

  deleteAccount: async (password: string) => {
    const currentEmail = get().user?.email;
    await api.auth.deleteAccount(password);
    if (currentEmail) {
      const filtered = getSavedAccounts().filter(
        (a) => a.email.toLowerCase() !== currentEmail.toLowerCase()
      );
      persistSavedAccounts(filtered);
      set({ savedAccounts: filtered });
    }
    removeAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN);
    removeAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);
    set({ user: null, token: null, isAuthenticated: false, isLoading: false });
  },

  switchAccount: async (email: string) => {
    const { savedAccounts } = get();
    const target = savedAccounts.find((a) => a.email.toLowerCase() === email.toLowerCase());
    if (!target) return;

    if (!target.token && !target.refreshToken) {
      throw new Error('SIGNED_OUT');
    }

    set({ isLoading: true });
    if (target.token) {
      setAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN, target.token);
    } else {
      removeAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN);
    }
    if (target.refreshToken) {
      setAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN, target.refreshToken);
    } else {
      removeAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);
    }

    try {
      const user = await api.auth.getMe();
      // Read the latest tokens in case Axios refreshed them during getMe()
      const latestToken = getAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN) || target.token;
      const latestRefresh = getAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN) || target.refreshToken;
      const updated = upsertAccount(user, latestToken, latestRefresh);
      set({
        user,
        token: latestToken,
        savedAccounts: updated,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (err) {
      if (isAuthError(err)) {
        const updated = clearSavedAccountTokens(email);
        removeAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN);
        removeAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);
        set({
          user: null,
          token: null,
          savedAccounts: updated,
          isAuthenticated: false,
          isLoading: false,
        });
      } else {
        set({ isLoading: false });
      }
      throw err;
    }
  },

  removeSavedAccount: (email: string) => {
    const accounts = getSavedAccounts().filter((a) => a.email.toLowerCase() !== email.toLowerCase());
    persistSavedAccounts(accounts);
    set({ savedAccounts: accounts });
    const { user } = get();
    if (user && user.email.toLowerCase() === email.toLowerCase()) {
      const refreshToken = getAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);
      if (getAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN)) {
        api.auth.logout(refreshToken).catch(() => {});
      }
      removeAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN);
      removeAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);
      set({ user: null, token: null, isAuthenticated: false });
    }
  },

  checkAuth: async () => {
    await hydrateAuthStorage();
    const savedAccounts = getSavedAccounts();
    const token = getAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN);
    const refreshToken = getAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);

    if (!token && !refreshToken) {
      set({ user: null, token: null, isAuthenticated: false, isLoading: false, savedAccounts });
      return;
    }

    try {
      const user = await api.auth.getMe();
      // Read freshly refreshed tokens AFTER getMe() completes to avoid overwriting with stale values
      const latestToken = getAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN) || token || '';
      const latestRefresh = getAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN) || refreshToken || undefined;
      const updatedAccounts = upsertAccount(user, latestToken, latestRefresh);
      set({
        user,
        token: latestToken,
        savedAccounts: updatedAccounts,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (err) {
      if (isAuthError(err)) {
        removeAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN);
        removeAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);
        set({
          user: null,
          token: null,
          isAuthenticated: false,
          isLoading: false,
          savedAccounts: getSavedAccounts(),
        });
      } else {
        // Offline or cold-start failure: preserve saved credentials rather than wiping them
        set({
          user: null,
          token,
          isAuthenticated: false,
          isLoading: false,
          savedAccounts,
        });
      }
    }
  },

  setUser: (user) => set({ user }),

  updateProfileState: (updatedProfile) => {
    const { user } = get();
    if (!user || !user.profile) return;
    set({
      user: {
        ...user,
        profile: {
          ...user.profile,
          ...updatedProfile,
        },
      },
    });
  },
}));
