/**
 * Minimal client-side identity: no OAuth provider credentials are available
 * in this environment, so this stores the user_id returned by POST /api/users
 * in localStorage instead of a real NextAuth session. Swap this for a
 * NextAuth session (Google/GitHub provider) and call upsertUser() from the
 * signIn callback -- everything downstream already keys off user_id.
 */

const STORAGE_KEY = "leetscope_user_id";

export function getStoredUserId(): number | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(STORAGE_KEY);
  return raw ? Number(raw) : null;
}

export function setStoredUserId(userId: number): void {
  window.localStorage.setItem(STORAGE_KEY, String(userId));
}

export function clearStoredUserId(): void {
  window.localStorage.removeItem(STORAGE_KEY);
}
