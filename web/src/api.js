/**
 * API client — talks to the FastAPI backend.
 *
 * In dev, requests go to /api/* and Vite proxies them to localhost:8000 (see
 * vite.config.js), so the session cookie is same-origin. Override with
 * VITE_API_BASE if the backend lives elsewhere.
 */
const BASE = import.meta.env.VITE_API_BASE ?? "";

async function getJSON(path) {
  const res = await fetch(`${BASE}${path}`, { credentials: "include" });
  if (!res.ok) {
    const err = new Error(`${res.status} ${res.statusText}`);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export function fetchMe() {
  return getJSON("/api/me");
}

export function fetchRuns() {
  return getJSON("/api/runs");
}

export function startGarminLogin() {
  // Full-page navigation: backend redirects (to Garmin, then back to the app).
  window.location.href = `${BASE}/api/auth/garmin/start`;
}

export async function logout() {
  await fetch(`${BASE}/api/auth/logout`, { method: "POST", credentials: "include" });
}

// Revoke Garmin access and delete all stored tokens + runs for this user.
export async function disconnect() {
  await fetch(`${BASE}/api/auth/disconnect`, { method: "POST", credentials: "include" });
}
