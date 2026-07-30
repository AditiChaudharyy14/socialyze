const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request(path) {
  const res = await fetch(`${API_BASE_URL}${path}`);
  if (!res.ok) {
    throw new Error(`Request to ${path} failed with status ${res.status}`);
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
