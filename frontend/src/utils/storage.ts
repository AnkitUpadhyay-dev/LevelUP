import { Capacitor } from '@capacitor/core';
import { Preferences } from '@capacitor/preferences';

export const AUTH_STORAGE_KEYS = {
  ACCESS_TOKEN: 'levelup_token',
  REFRESH_TOKEN: 'levelup_refresh_token',
  SAVED_ACCOUNTS: 'levelup_saved_accounts',
} as const;

const TRACKED_KEYS = Object.values(AUTH_STORAGE_KEYS);

const isNative = (): boolean => {
  try {
    return Capacitor.isNativePlatform();
  } catch {
    return false;
  }
};

/**
 * Hydrate WebView localStorage from native Android/iOS SharedPreferences
 * once at app startup so saved sessions and 1-click profiles survive
 * WebView cache clears.
 */
let hydrationPromise: Promise<void> | null = null;

export function hydrateAuthStorage(): Promise<void> {
  if (!isNative()) return Promise.resolve();
  if (!hydrationPromise) {
    hydrationPromise = Promise.all(
      TRACKED_KEYS.map(async (key) => {
        try {
          const { value } = await Preferences.get({ key });
          if (value !== null) {
            localStorage.setItem(key, value);
          } else {
            // Migrate any pre-existing WebView localStorage value into native Preferences
            const legacy = localStorage.getItem(key);
            if (legacy !== null) {
              await Preferences.set({ key, value: legacy });
            }
          }
        } catch (err) {
          console.error(`Failed to hydrate key ${key}`, err);
        }
      })
    ).then(() => undefined);
  }
  return hydrationPromise;
}

export function getAuthItem(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

export function setAuthItem(key: string, value: string): void {
  try {
    localStorage.setItem(key, value);
  } catch (err) {
    console.error(`Failed to write localStorage key ${key}`, err);
  }
  if (isNative()) {
    Preferences.set({ key, value }).catch((err) => {
      console.error(`Failed to persist native preference ${key}`, err);
    });
  }
}

export function removeAuthItem(key: string): void {
  try {
    localStorage.removeItem(key);
  } catch {
    // ignore
  }
  if (isNative()) {
    Preferences.remove({ key }).catch(() => {});
  }
}
