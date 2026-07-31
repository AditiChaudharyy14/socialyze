import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Link2 } from "lucide-react";
import { useAuth } from "../src/AuthContext.jsx";
import { getConnectStartUrl, postConnectManual } from "../lib/api.js";

export default function Connect() {
  const { logout, refreshConnection } = useAuth();
  const navigate = useNavigate();

  const [redirecting, setRedirecting] = useState(false);
  const [startError, setStartError] = useState(null);

  const [showManual, setShowManual] = useState(false);
  const [manualToken, setManualToken] = useState("");
  const [manualSubmitting, setManualSubmitting] = useState(false);
  const [manualError, setManualError] = useState(null);

  async function handleConnect() {
    setStartError(null);
    setRedirecting(true);
    try {
      const { authorize_url } = await getConnectStartUrl();
      window.location.href = authorize_url;
    } catch (err) {
      setStartError(err.message);
      setRedirecting(false);
    }
  }

  async function handleManualSubmit(e) {
    e.preventDefault();
    setManualError(null);
    setManualSubmitting(true);
    try {
      await postConnectManual(manualToken.trim());
      await refreshConnection();
      navigate("/", { replace: true });
    } catch (err) {
      setManualError(err.message);
    } finally {
      setManualSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-bg p-4">
      <div className="w-full max-w-md rounded-2xl border border-border bg-surface/60 p-8 shadow-2xl shadow-black/30 backdrop-blur-xl">
        <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-accent/15 text-accent">
          <Link2 className="h-5 w-5" strokeWidth={1.75} />
        </div>

        <h1 className="mt-5 font-serif text-2xl font-medium tracking-wide text-text">
          Connect your Instagram Business account
        </h1>
        <p className="mt-2 text-sm text-muted">
          Socialyze reads your analytics straight from the Instagram Graph API. You'll need an
          Instagram <span className="text-text">Business</span> or <span className="text-text">Creator</span>{" "}
          account (a personal account won't work) linked to a Facebook Page, since that's what the
          Graph API requires to expose insights.
        </p>
        <p className="mt-2 text-sm text-muted">
          This step is optional - you can explore the dashboard first and connect later from
          Settings.
        </p>

        <button
          type="button"
          onClick={handleConnect}
          disabled={redirecting}
          className="mt-8 w-full rounded-lg bg-accent px-3 py-2.5 text-sm font-medium text-bg transition-opacity duration-[180ms] hover:opacity-90 disabled:opacity-50"
        >
          {redirecting ? "Redirecting to Instagram…" : "Connect Instagram"}
        </button>
        {startError && <p className="mt-2 text-sm text-red-400">{startError}</p>}

        <div className="mt-6 flex items-center gap-3">
          <div className="h-px flex-1 bg-border" />
          <span className="text-xs text-faint">or</span>
          <div className="h-px flex-1 bg-border" />
        </div>

        {!showManual ? (
          <button
            type="button"
            onClick={() => setShowManual(true)}
            className="mt-6 w-full text-center text-sm font-medium text-muted transition-colors duration-[180ms] hover:text-text"
          >
            Paste an access token manually
          </button>
        ) : (
          <form onSubmit={handleManualSubmit} className="mt-6 flex flex-col gap-3">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="manualToken" className="text-sm font-medium text-muted">
                Instagram access token
              </label>
              <p className="text-xs text-faint">
                For local testing when OAuth redirects aren't set up yet — paste a token generated
                via the Graph API Explorer or app.services.exchange_token.
              </p>
              <input
                id="manualToken"
                type="text"
                required
                value={manualToken}
                onChange={(e) => setManualToken(e.target.value)}
                placeholder="IGQ..."
                className="rounded-lg border border-border bg-bg/60 px-3 py-2 text-sm text-text outline-none transition-colors duration-[180ms] placeholder:text-muted/60 focus:border-accent"
              />
            </div>

            {manualError && <p className="text-sm text-red-400">{manualError}</p>}

            <button
              type="submit"
              disabled={manualSubmitting || !manualToken.trim()}
              className="rounded-lg border border-border px-3 py-2 text-sm font-medium text-text transition-colors duration-[180ms] hover:border-accent/40 disabled:opacity-50"
            >
              {manualSubmitting ? "Connecting…" : "Save token"}
            </button>
          </form>
        )}

        <p className="mt-8 text-center text-sm text-muted">
          <button
            type="button"
            onClick={() => navigate("/", { replace: true })}
            className="font-medium text-accent hover:underline"
          >
            Skip for now
          </button>
        </p>

        <p className="mt-2 text-center text-sm text-muted">
          Not the right account?{" "}
          <button
            type="button"
            onClick={logout}
            className="font-medium text-accent hover:underline"
          >
            Log out
          </button>
        </p>
      </div>
    </div>
  );
}
