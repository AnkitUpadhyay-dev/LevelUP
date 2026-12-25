import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import {
  User, Profile, Quest, QuestCompletionResult, Goal, Hobby,
  ScheduleBlock, FreeTimeSlot, ProgressionOverview, Habit,
  Workout, WorkoutLog, DailyReport, WeeklyReport,
  Achievement, NotificationItem
} from '../types';
import { useNetworkStore } from '../store/networkStore';
import { AUTH_STORAGE_KEYS, getAuthItem, setAuthItem, removeAuthItem } from '../utils/storage';

export const APP_VERSION = '1.0.0';

const API_BASE_URL = (import.meta as any).env?.VITE_API_URL || '/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 65000, // 65s timeout accommodates Render free-tier cold starts (~50-60s)
  headers: {
    'Content-Type': 'application/json',
  },
});

// Track slow requests (>3.5s) to notify user when Render backend is waking from spin-down
let slowRequestCount = 0;
const requestTimers = new WeakMap<object, ReturnType<typeof setTimeout>>();

function startSlowTimer(config: InternalAxiosRequestConfig) {
  const timer = setTimeout(() => {
    slowRequestCount += 1;
    useNetworkStore.getState().setServerWaking(true);
  }, 3500);
  requestTimers.set(config, timer);
}

function clearSlowTimer(config?: InternalAxiosRequestConfig) {
  if (!config) return;
  const timer = requestTimers.get(config);
  if (timer) {
    clearTimeout(timer);
    requestTimers.delete(config);
  }
  if (slowRequestCount > 0) {
    slowRequestCount = Math.max(0, slowRequestCount - 1);
    if (slowRequestCount === 0) {
      useNetworkStore.getState().setServerWaking(false);
    }
  }
}

// Attach JWT token from storage automatically
apiClient.interceptors.request.use((config) => {
  const token = getAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  startSlowTimer(config);
  return config;
});

function syncRefreshedTokensToSavedAccounts(
  oldRefreshToken: string,
  newAccessToken: string,
  newRefreshToken?: string,
  refreshedEmail?: string
) {
  try {
    const raw = getAuthItem(AUTH_STORAGE_KEYS.SAVED_ACCOUNTS);
    if (!raw) return;
    const accounts = JSON.parse(raw);
    if (!Array.isArray(accounts)) return;
    let changed = false;
    const updated = accounts.map((acc: any) => {
      const emailMatch =
        refreshedEmail &&
        typeof acc.email === 'string' &&
        acc.email.toLowerCase() === refreshedEmail.toLowerCase();
      const tokenMatch = acc.refreshToken === oldRefreshToken;
      if (emailMatch || tokenMatch) {
        changed = true;
        return {
          ...acc,
          token: newAccessToken,
          refreshToken: newRefreshToken ?? acc.refreshToken,
          lastActive: Date.now(),
        };
      }
      return acc;
    });
    if (changed) {
      setAuthItem(AUTH_STORAGE_KEYS.SAVED_ACCOUNTS, JSON.stringify(updated));
    }
  } catch {
    // ignore storage parse issues
  }
}

// Shared refresh promise prevents race conditions across concurrent 401 responses
let refreshPromise: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = getAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);
  if (!refreshToken) return null;

  if (!refreshPromise) {
    refreshPromise = axios
      .post(
        `${API_BASE_URL}/auth/refresh`,
        { refresh_token: refreshToken },
        { timeout: 65000, headers: { 'Content-Type': 'application/json' } }
      )
      .then((res) => {
        const { access_token, refresh_token: nextRefresh, user } = res.data;
        if (access_token) {
          setAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN, access_token);
        }
        if (nextRefresh) {
          setAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN, nextRefresh);
        }
        if (access_token) {
          syncRefreshedTokensToSavedAccounts(refreshToken, access_token, nextRefresh, user?.email);
        }
        return access_token || null;
      })
      .catch((err: AxiosError) => {
        // Only wipe tokens when the server explicitly rejects the refresh token (401/403).
        // Never wipe sessions on transient offline blips or Render cold-start timeouts.
        const status = err?.response?.status;
        if (status === 401 || status === 403) {
          removeAuthItem(AUTH_STORAGE_KEYS.ACCESS_TOKEN);
          removeAuthItem(AUTH_STORAGE_KEYS.REFRESH_TOKEN);
        }
        return null;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }

  return refreshPromise;
}

interface RetryableConfig extends InternalAxiosRequestConfig {
  _retryCount?: number;
  _authRetried?: boolean;
}

apiClient.interceptors.response.use(
  (response) => {
    clearSlowTimer(response.config);
    return response;
  },
  async (error: AxiosError) => {
    const config = error.config as RetryableConfig | undefined;
    clearSlowTimer(config);

    if (!config) return Promise.reject(error);

    const status = error.response?.status;
    const url = config.url || '';

    // 1. Automatic 401 token refresh (skip on auth endpoints themselves)
    const isAuthRoute = url.includes('/auth/login') || url.includes('/auth/register') || url.includes('/auth/refresh');
    if (status === 401 && !config._authRetried && !isAuthRoute) {
      config._authRetried = true;
      const newAccessToken = await refreshAccessToken();
      if (newAccessToken) {
        config.headers.Authorization = `Bearer ${newAccessToken}`;
        return apiClient(config);
      }
    }

    // 2. Retry transient network / cold-start gateway errors (GET only, up to 2 retries with backoff)
    const method = (config.method || 'get').toLowerCase();
    const isTransient = !error.response || status === 502 || status === 503 || status === 504 || error.code === 'ECONNABORTED';
    const retryCount = config._retryCount || 0;
    if (method === 'get' && isTransient && retryCount < 2 && navigator.onLine !== false) {
      config._retryCount = retryCount + 1;
      const delayMs = 1500 * Math.pow(2, retryCount);
      await new Promise((resolve) => setTimeout(resolve, delayMs));
      return apiClient(config);
    }

    return Promise.reject(error);
  }
);

// API Methods
export const api = {
  // App metadata
  app: {
    checkVersion: async () => {
      const res = await apiClient.get(`/app/version?client_version=${encodeURIComponent(APP_VERSION)}`);
      return res.data;
    },
  },

  // Auth
  auth: {
    login: async (email: string, password: string) => {
      const res = await apiClient.post('/auth/login', { email, password });
      return res.data;
    },
    register: async (email: string, password: string, name: string) => {
      const res = await apiClient.post('/auth/register', { email, password, name });
      return res.data;
    },
    verifyEmail: async (token: string) => {
      const res = await apiClient.get(`/auth/verify-email/${encodeURIComponent(token)}`);
      return res.data;
    },
    logout: async (refreshToken?: string | null) => {
      const res = await apiClient.post('/auth/logout', { refresh_token: refreshToken || null });
      return res.data;
    },
    deleteAccount: async (password: string) => {
      const res = await apiClient.delete('/auth/account', { data: { password } });
      return res.data;
    },
    getMe: async (): Promise<User> => {
      const res = await apiClient.get('/auth/me');
      return res.data;
    },
  },

  // Users & Onboarding
  users: {
    getProfile: async (): Promise<Profile> => {
      const res = await apiClient.get('/users/profile');
      return res.data;
    },
    updateProfile: async (data: Partial<User>): Promise<User> => {
      const res = await apiClient.put('/users/profile', data);
      return res.data;
    },
    onboard: async (onboardingData: any): Promise<User> => {
      const res = await apiClient.post('/users/onboard', onboardingData);
      return res.data;
    },
    useRecoveryToken: async (activity_type: string) => {
      const res = await apiClient.post(`/users/recovery-tokens/use?activity_type=${activity_type}`);
      return res.data;
    },
  },

  // Goals & Hobbies
  goals: {
    getAll: async (): Promise<Goal[]> => {
      const res = await apiClient.get('/goals');
      return res.data;
    },
    create: async (goal: Partial<Goal>): Promise<Goal> => {
      const res = await apiClient.post('/goals', goal);
      return res.data;
    },
    update: async (id: number, goal: Partial<Goal>): Promise<Goal> => {
      const res = await apiClient.put(`/goals/${id}`, goal);
      return res.data;
    },
    delete: async (id: number) => {
      const res = await apiClient.delete(`/goals/${id}`);
      return res.data;
    },
    getHobbies: async (): Promise<Hobby[]> => {
      const res = await apiClient.get('/goals/hobbies/list');
      return res.data;
    },
    addHobby: async (hobby: Partial<Hobby>): Promise<Hobby> => {
      const res = await apiClient.post('/goals/hobbies/add', hobby);
      return res.data;
    },
    updateHobby: async (id: number, hobby: Partial<Hobby>): Promise<Hobby> => {
      const res = await apiClient.put(`/goals/hobbies/${id}`, hobby);
      return res.data;
    },
    deleteHobby: async (id: number) => {
      const res = await apiClient.delete(`/goals/hobbies/${id}`);
      return res.data;
    },
  },

  // Schedules
  schedules: {
    getAll: async (): Promise<ScheduleBlock[]> => {
      const res = await apiClient.get('/schedules');
      return res.data;
    },
    create: async (block: Partial<ScheduleBlock>): Promise<ScheduleBlock> => {
      const res = await apiClient.post('/schedules', block);
      return res.data;
    },
    update: async (id: number, block: Partial<ScheduleBlock>): Promise<ScheduleBlock> => {
      const res = await apiClient.put(`/schedules/${id}`, block);
      return res.data;
    },
    delete: async (id: number) => {
      const res = await apiClient.delete(`/schedules/${id}`);
      return res.data;
    },
    getFreeSlots: async (dayOfWeek: number = -1): Promise<FreeTimeSlot[]> => {
      const res = await apiClient.get(`/schedules/free-slots?day_of_week=${dayOfWeek}`);
      return res.data;
    },
  },

  // Quests
  quests: {
    getQuests: async (dateStr?: string): Promise<Quest[]> => {
      const url = dateStr ? `/quests?target_date=${dateStr}` : '/quests';
      const res = await apiClient.get(url);
      return res.data;
    },
    generate: async (dateStr?: string): Promise<Quest[]> => {
      const url = dateStr ? `/quests/generate?target_date=${dateStr}` : '/quests/generate';
      const res = await apiClient.post(url);
      return res.data;
    },
    create: async (quest: Partial<Quest>): Promise<Quest> => {
      const res = await apiClient.post('/quests', quest);
      return res.data;
    },
    start: async (id: number): Promise<Quest> => {
      const res = await apiClient.post(`/quests/${id}/start`);
      return res.data;
    },
    complete: async (id: number): Promise<QuestCompletionResult> => {
      const res = await apiClient.post(`/quests/${id}/complete`);
      return res.data;
    },
    reschedule: async (id: number, actionData: { action: string; new_start_time?: string; new_end_time?: string; shorter_duration_minutes?: number }): Promise<Quest> => {
      const res = await apiClient.post(`/quests/${id}/reschedule`, actionData);
      return res.data;
    },
    delete: async (id: number) => {
      const res = await apiClient.delete(`/quests/${id}`);
      return res.data;
    },
  },

  // Progression
  progression: {
    getOverview: async (): Promise<ProgressionOverview> => {
      const res = await apiClient.get('/progression/overview');
      return res.data;
    },
  },

  // Habits
  habits: {
    getAll: async (): Promise<Habit[]> => {
      const res = await apiClient.get('/habits');
      return res.data;
    },
    create: async (habit: Partial<Habit>): Promise<Habit> => {
      const res = await apiClient.post('/habits', habit);
      return res.data;
    },
    toggleLog: async (id: number) => {
      const res = await apiClient.post(`/habits/${id}/log`);
      return res.data;
    },
    delete: async (id: number) => {
      const res = await apiClient.delete(`/habits/${id}`);
      return res.data;
    },
  },

  // Workouts
  workouts: {
    getAll: async (): Promise<Workout[]> => {
      const res = await apiClient.get('/workouts');
      return res.data;
    },
    create: async (workout: Partial<Workout>): Promise<Workout> => {
      const res = await apiClient.post('/workouts', workout);
      return res.data;
    },
    logWorkout: async (workout_id: number, sets_reps?: any, notes?: string): Promise<WorkoutLog> => {
      const res = await apiClient.post('/workouts/log', {
        workout_id,
        sets_reps_json: sets_reps,
        notes
      });
      return res.data;
    },
    getLogs: async (): Promise<WorkoutLog[]> => {
      const res = await apiClient.get('/workouts/logs');
      return res.data;
    },
  },

  // Achievements
  achievements: {
    getAll: async (): Promise<Achievement[]> => {
      const res = await apiClient.get('/achievements');
      return res.data;
    },
  },

  // Notifications
  notifications: {
    getAll: async (): Promise<NotificationItem[]> => {
      const res = await apiClient.get('/notifications');
      return res.data;
    },
    markRead: async (id: number): Promise<NotificationItem> => {
      const res = await apiClient.put(`/notifications/${id}/read`);
      return res.data;
    },
    markAllRead: async () => {
      const res = await apiClient.put('/notifications/read-all');
      return res.data;
    },
    registerDeviceToken: async (token: string, platform: 'android' | 'ios' | 'web' = 'android') => {
      const res = await apiClient.post('/notifications/device-token', { token, platform });
      return res.data;
    },
  },

  // AI Personal Coach & Tactical Guide
  ai: {
    chat: async (message: string, history: Array<{ role: string; content: string }> = []) => {
      const res = await apiClient.post('/ai/coach', { message, history });
      return res.data;
    },
    askQuestGuide: async (data: {
      quest_id?: number;
      quest_title: string;
      quest_category: string;
      quest_duration: number;
      quest_notes?: string;
      user_query: string;
      history?: Array<{ role: string; content: string }>;
    }) => {
      const res = await apiClient.post('/ai/quest-guide', data);
      return res.data;
    },
  },

  // Analytics
  analytics: {
    getDaily: async (dateStr?: string): Promise<DailyReport> => {
      const url = dateStr ? `/analytics/daily?target_date=${dateStr}` : '/analytics/daily';
      const res = await apiClient.get(url);
      return res.data;
    },
    getWeekly: async (): Promise<WeeklyReport> => {
      const res = await apiClient.get('/analytics/weekly');
      return res.data;
    },
  },

  // Research Modules
  research: {
    getFatigueState: async () => {
      const res = await apiClient.get('/research/fatigue/state');
      return res.data;
    },
    logFatigue: async (data: {
      session_rpe: number;
      duration_minutes: number;
      heart_rate_avg?: number;
      heart_rate_max?: number;
      resting_hr?: number;
      is_cognitive?: boolean;
      pain_or_illness?: boolean;
      notes?: string;
    }) => {
      const res = await apiClient.post('/research/fatigue/log', data);
      return res.data;
    },
    selectBanditQuest: async (data: {
      target_hour?: number;
      target_dow?: number;
      readiness_tsb?: number;
      pain_or_illness?: boolean;
      consecutive_skips?: number;
    }) => {
      const res = await apiClient.post('/research/bandit/select', data);
      return res.data;
    },
    banditFeedback: async (data: {
      quest_id: number;
      arm_id: number;
      completed: boolean;
      context?: number[];
      shaped_reward?: boolean;
    }) => {
      const res = await apiClient.post('/research/bandit/feedback', data);
      return res.data;
    },
    getProgressionCurves: async () => {
      const res = await apiClient.get('/research/gamification/curves');
      return res.data;
    },
    getAdherenceRisk: async () => {
      const res = await apiClient.get('/research/adherence/risk');
      return res.data;
    },
  },
};
