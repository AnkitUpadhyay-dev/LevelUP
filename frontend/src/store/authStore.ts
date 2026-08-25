import { create } from 'zustand';
import { User, Profile } from '../types';
import { api } from '../services/api';

interface AuthState {
  user: User | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name: string) => Promise<void>;
  logout: () => void;
  checkAuth: () => Promise<void>;
  setUser: (user: User | null) => void;
  updateProfileState: (profile: Partial<Profile>) => void;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  token: localStorage.getItem('levelup_token'),
  isLoading: true,
  isAuthenticated: !!localStorage.getItem('levelup_token'),

  login: async (email, password) => {
    set({ isLoading: true });
    try {
      const data = await api.auth.login(email, password);
      localStorage.setItem('levelup_token', data.access_token);
      set({
        user: data.user,
        token: data.access_token,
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
      set({
        user: data.user,
        token: data.access_token,
        isAuthenticated: true,
        isLoading: false,
      });
    } catch (err) {
      set({ isLoading: false });
      throw err;
    }
  },

  logout: () => {
    localStorage.removeItem('levelup_token');
    set({ user: null, token: null, isAuthenticated: false, isLoading: false });
  },

  checkAuth: async () => {
    const token = localStorage.getItem('levelup_token');
    if (!token) {
      set({ user: null, isAuthenticated: false, isLoading: false });
      return;
    }

    try {
      const user = await api.auth.getMe();
      set({ user, isAuthenticated: true, isLoading: false });
    } catch (err) {
      localStorage.removeItem('levelup_token');
      set({ user: null, token: null, isAuthenticated: false, isLoading: false });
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
