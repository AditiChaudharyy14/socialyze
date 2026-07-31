import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { getConnectStatus, postLogin, postSignup } from "../lib/api.js";

const TOKEN_STORAGE_KEY = "socialyze_token";
const AuthContext = createContext(null);

// The JWT's `sub` claim is the user's email (see backend/app/services/auth.py) -
// decoding it client-side avoids adding a /auth/me round trip just to display it.
function decodeEmail(token) {
  if (!token) return null;
  try {
    const payload = token.split(".")[1];
    const base64 = payload.replace(/-/g, "+").replace(/_/g, "/");
    return JSON.parse(atob(base64)).sub ?? null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_STORAGE_KEY));
  const email = useMemo(() => decodeEmail(token), [token]);

  // null = not yet known (still checking, or logged out). Kept distinct
  // from false so App.jsx can show a loading state instead of briefly
  // flashing the /connect gate for a user who's actually already connected.
  const [connected, setConnected] = useState(null);

  const refreshConnection = useCallback(async () => {
    try {
      const status = await getConnectStatus();
      setConnected(status.connected);
    } catch {
      setConnected(false);
    }
  }, []);

  useEffect(() => {
    if (token) {
      refreshConnection();
    } else {
      setConnected(null);
    }
  }, [token, refreshConnection]);

  const login = useCallback(async (email, password) => {
    const { access_token } = await postLogin(email, password);
    localStorage.setItem(TOKEN_STORAGE_KEY, access_token);
    setToken(access_token);
  }, []);

  const signup = useCallback(async (email, password) => {
    const { access_token } = await postSignup(email, password);
    localStorage.setItem(TOKEN_STORAGE_KEY, access_token);
    setToken(access_token);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setToken(null);
    setConnected(null);
  }, []);

  const value = {
    token,
    email,
    isAuthenticated: Boolean(token),
    connected,
    refreshConnection,
    login,
    signup,
    logout,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
