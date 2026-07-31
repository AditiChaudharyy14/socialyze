import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../src/AuthContext.jsx";
import { getConnectCallback } from "../lib/api.js";

// Where Instagram redirects the browser back to after the user approves
// (or denies) access on instagram.com - see app/routers/connect.py for why
// this has to be a frontend route rather than hitting the backend directly.
export default function ConnectCallback() {
  const [searchParams] = useSearchParams();
  const { refreshConnection } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState(null);
  const ranOnce = useRef(false);

  useEffect(() => {
    if (ranOnce.current) return;
    ranOnce.current = true;

    const deniedReason = searchParams.get("error_description") || searchParams.get("error");
    if (deniedReason) {
      setError(deniedReason);
      return;
    }

    const code = searchParams.get("code");
    const state = searchParams.get("state");
    if (!code || !state) {
      setError("Instagram didn't return the expected authorization details.");
      return;
    }

    getConnectCallback(code, state)
      .then(async () => {
        await refreshConnection();
        navigate("/", { replace: true });
      })
      .catch((err) => setError(err.message));
  }, [searchParams, refreshConnection, navigate]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-bg p-4">
      <div className="w-full max-w-sm rounded-2xl border border-border bg-surface/60 p-8 text-center shadow-2xl shadow-black/30 backdrop-blur-xl">
        {error ? (
          <>
            <h1 className="font-serif text-xl font-medium text-text">Couldn't connect Instagram</h1>
            <p className="mt-2 text-sm text-red-400">{error}</p>
            <Link
              to="/connect"
              className="mt-6 inline-block rounded-lg bg-accent px-4 py-2 text-sm font-medium text-bg transition-opacity duration-[180ms] hover:opacity-90"
            >
              Try again
            </Link>
          </>
        ) : (
          <>
            <h1 className="font-serif text-xl font-medium text-text">Connecting your account…</h1>
            <p className="mt-2 text-sm text-muted">Finishing up with Instagram, one moment.</p>
          </>
        )}
      </div>
    </div>
  );
}
