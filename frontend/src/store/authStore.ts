import { create } from 'zustand';
import { User, Profile } from '../types';
import { api } from '../services/api';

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

const ACCOUNTS_STORAGE_KEY = 'levelup_saved_accounts';

const getSavedAccounts = (): SavedAccount[] => {
  try {
    const raw = localStorage.getItem(ACCOUNTS_STORAGE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
};

const persistSavedAccounts = (accounts: SavedAccount[]) => {
  try {
    localStorage.setItem(ACCOUNTS_STORAGE_KEY, JSON.stringify(accounts));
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

interface AuthState {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  savedAccounts: SavedAccount[];
  
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name: string) => Promise<void>;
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
  token: localStorage.getItem('levelup_token'),
  isLoading: true,
  isAuthenticated: !!localStorage.getItem('levelup_token'),
  savedAccounts: getSavedAccounts(),

  login: async (email, password) => {
    set({ isLoading: true });
    try {
      const data = await api.auth.login(email, password);
      localStorage.setItem('levelup_token', data.access_token);
      if (data.refresh_token) {
        localStorage.setItem('levelup_refresh_token', data.refresh_token);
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
      localStorage.setItem('levelup_token', data.access_token);
      if (data.refresh_token) {
        localStorage.setItem('levelup_refresh_token', data.refresh_token);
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

  logout: () => {
    const refreshToken = localStorage.getItem('levelup_refresh_token');
    if (localStorage.getItem('levelup_token')) {
      api.auth.logout(refreshToken).catch(() => {});
    }
    localStorage.removeItem('levelup_token');
    localStorage.removeItem('levelup_refresh_token');
    set({ user: null, token: null, isAuthenticated: false, isLoading: false });
  },

  deleteAccount: async (password: string) => {
    const currentEmail = get().user?.email;
    await api.auth.deleteAccount(password);
    if (currentEmail) {
      const filtered = getSavedAccounts().filter((a) => a.email.toLowerCase() !== currentEmail.toLowerCase());
      persistSavedAccounts(filtered);
      set({ savedAccounts: filtered });
    }
    localStorage.removeItem('levelup_token');
    localStorage.removeItem('levelup_refresh_token');
    set({ user: null, token: null, isAuthenticated: false, isLoading: false });
  },

  switchAccount: async (email: string) => {
    const { savedAccounts } = get();
    const target = savedAccounts.find((a) => a.email.toLowerCase() === email.toLowerCase());
    if (!target) return;

    set({ isLoading: true });
    localStorage.setItem('levelup_token', target.token);
    if (target.refreshToken) {
      localStorage.setItem('levelup_refresh_token', target.refreshToken);
    }
    try {
      const user = await api.auth.getMe();
      const latestToken = localStorage.getItem('levelup_token') || target.token;
      const latestRefresh = localStorage.getItem('levelup_refresh_token') || target.refreshToken;
      const updated = upsertAccount(user, latestToken, latestRefresh);
      set({
        user,
        token: latestToken,
        savedAccounts: updated,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (err) {
      // Token expired or invalid, remove token and let user enter password
      localStorage.removeItem('levelup_token');
      localStorage.removeItem('levelup_refresh_token');
      set({
        user: null,
        token: null,
        isAuthenticated: false,
        isLoading: false,
      });
      throw err;
    }
  },

  removeSavedAccount: (email: string) => {
    const accounts = getSavedAccounts().filter((a) => a.email.toLowerCase() !== email.toLowerCase());
    persistSavedAccounts(accounts);
    set({ savedAccounts: accounts });
    const { user } = get();
    if (user && user.email.toLowerCase() === email.toLowerCase()) {
      localStorage.removeItem('levelup_token');
      set({ user: null, token: null, isAuthenticated: false });
    }
  },

  checkAuth: async () => {
    const token = localStorage.getItem('levelup_token');
    if (!token) {
      set({ user: null, isAuthenticated: false, isLoading: false, savedAccounts: getSavedAccounts() });
      return;
    }

    try {
      const user = await api.auth.getMe();
      const updatedAccounts = upsertAccount(user, token);
      set({ user, token, savedAccounts: updatedAccounts, isAuthenticated: true, isLoading: false });
    } catch (err) {
      localStorage.removeItem('levelup_token');
      set({ user: null, token: null, isAuthenticated: false, isLoading: false, savedAccounts: getSavedAccounts() });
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
