const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request(path) {
  const res = await fetch(`${API_BASE_URL}${path}`);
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

export function postSignup(email, password) {
  return postAuth("/auth/signup", email, password);
}

export function postLogin(email, password) {
  return postAuth("/auth/login", email, password);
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
