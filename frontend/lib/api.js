const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

// Same key AuthContext.jsx stores the JWT under. Read directly here (rather
// than threading the token through every call site) so every request that
// can be personalized - e.g. /instagram/* picking the caller's own
// connected account over the shared .env token - just is, automatically.
const TOKEN_STORAGE_KEY = "socialyze_token";

function authHeaders() {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request(path) {
  const res = await fetch(`${API_BASE_URL}${path}`, { headers: authHeaders() });
  if (!res.ok) {
    throw new Error(`Request to ${path} failed with status ${res.status}`);
  }
  return res.json();
}

async function extractErrorMessage(res, fallback) {
  try {
    const body = await res.json();
    return body.detail || fallback;
  } catch {
    return fallback;
  }
}

async function postAuth(path, email, password) {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, `Request to ${path} failed with status ${res.status}`));
  }
  return res.json();
}

async function postAuthed(path, body) {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, `Request to ${path} failed with status ${res.status}`));
  }
  return res.json();
}

export function postSignup(email, password) {
  return postAuth("/auth/signup", email, password);
}

export function postLogin(email, password) {
  return postAuth("/auth/login", email, password);
}

// Response is { message, reset_token }. reset_token is only present because
// this project has no real email delivery - see backend/app/routers/auth.py -
// so the frontend has to surface it directly instead of the user getting it by email.
export async function postForgotPassword(email) {
  const res = await fetch(`${API_BASE_URL}/auth/forgot-password`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
  });
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, "Request to /auth/forgot-password failed"));
  }
  return res.json();
}

export async function postResetPassword(token, newPassword) {
  const res = await fetch(`${API_BASE_URL}/auth/reset-password`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token, new_password: newPassword }),
  });
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, "Request to /auth/reset-password failed"));
  }
  return res.json();
}

export function getProfile() {
  return request("/instagram/profile");
}

export function getRecentMedia() {
  return request("/instagram/media");
}

export function getInsights() {
  return request("/insights");
}

export function getAudience() {
  return request("/instagram/audience");
}

export function getBestTime() {
  return request("/analytics/best-time");
}

export function getForecast() {
  return request("/analytics/forecast");
}

export async function postCollect() {
  const res = await fetch(`${API_BASE_URL}/collect`, { method: "POST" });
  if (!res.ok) {
    throw new Error(
      await extractErrorMessage(res, `Request to /collect failed with status ${res.status}`)
    );
  }
  return res.json();
}

export function getConnectStatus() {
  return request("/connect/instagram/status");
}

export function getConnectStartUrl() {
  return request("/connect/instagram/start");
}

export function getConnectCallback(code, state) {
  const params = new URLSearchParams({ code, state });
  return request(`/connect/instagram/callback?${params.toString()}`);
}

export function postConnectManual(accessToken) {
  return postAuthed("/connect/instagram/manual", { access_token: accessToken });
}

export async function postMlTrain() {
  const res = await fetch(`${API_BASE_URL}/ml/train`, { method: "POST" });
  if (!res.ok) {
    throw new Error(
      await extractErrorMessage(res, `Request to /ml/train failed with status ${res.status}`)
    );
  }
  return res.json();
}

export function getMlInsights() {
  return request("/ml/insights");
}
