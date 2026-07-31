import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../src/AuthContext.jsx";
import { getProfile, postCollect } from "../lib/api.js";

function formatTimestamp(value) {
  if (!value) return null;
  return new Date(value).toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

const CARD = "rounded-xl border border-border bg-surface/60 p-6 shadow-lg shadow-black/20 backdrop-blur-xl transition-all duration-[180ms] hover:border-accent/30";

export default function Settings() {
  const { email, connected, logout } = useAuth();

  const [profile, setProfile] = useState(null);
  const [profileError, setProfileError] = useState(null);

  const [refreshing, setRefreshing] = useState(false);
  const [refreshStatus, setRefreshStatus] = useState(null);

  const [collecting, setCollecting] = useState(false);
  const [lastSnapshot, setLastSnapshot] = useState(null);
  const [collectError, setCollectError] = useState(null);

  useEffect(() => {
    getProfile()
      .then(setProfile)
      .catch((err) => setProfileError(err.message));
  }, []);

  async function handleRefresh() {
    setRefreshing(true);
    setRefreshStatus(null);
    try {
      await postCollect();
      setProfile(await getProfile());
      setRefreshStatus("Refreshed just now.");
    } catch (err) {
      setRefreshStatus(`Refresh failed: ${err.message}`);
    } finally {
      setRefreshing(false);
    }
  }

  async function handleCollect() {
    setCollecting(true);
    setCollectError(null);
    try {
      setLastSnapshot(await postCollect());
    } catch (err) {
      setCollectError(err.message);
    } finally {
      setCollecting(false);
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h2 className="font-serif text-2xl font-medium text-text">Settings</h2>
        <p className="mt-1 text-sm text-muted">
          Manage your account, Instagram connection, and stored analytics data.
        </p>
      </div>

      <div className={CARD}>
        <h3 className="font-serif text-lg font-medium text-text">Account</h3>
        <p className="mt-1 text-xs text-muted">Signed in with this email.</p>
        <p className="mt-4 text-sm text-text">{email ?? "Unknown user"}</p>
        <button
          type="button"
          onClick={logout}
          className="mt-4 rounded-lg border border-border px-3 py-2 text-sm font-medium text-muted transition-colors duration-[180ms] hover:border-accent/40 hover:text-text"
        >
          Log out
        </button>
      </div>

      <div className={CARD}>
        <h3 className="font-serif text-lg font-medium text-text">Instagram Connection</h3>
        <p className="mt-1 text-xs text-muted">The account currently linked via the Graph API.</p>

        {connected === false && (
          <p className="mt-4 text-sm text-text">
            Not connected — the dashboard is showing data from the app's shared account. Connect
            your own Instagram Business or Creator account to see your own analytics.
          </p>
        )}

        {profileError ? (
          <p className="mt-4 text-sm text-red-400">Failed to load Instagram data: {profileError}</p>
        ) : (
          <p className="mt-4 text-sm text-text">
            {connected === false ? "Currently viewing" : "Connected as"}{" "}
            <span className="font-serif font-medium text-accent">
              @{profile?.username ?? "…"}
            </span>
          </p>
        )}

        <div className="mt-4 flex flex-wrap gap-3">
          <button
            type="button"
            onClick={handleRefresh}
            disabled={refreshing}
            className="rounded-lg bg-accent px-3 py-2 text-sm font-medium text-bg transition-opacity duration-[180ms] hover:opacity-90 disabled:opacity-50"
          >
            {refreshing ? "Refreshing…" : "Refresh data"}
          </button>
          <Link
            to="/connect"
            className="rounded-lg border border-border px-3 py-2 text-sm font-medium text-text transition-colors duration-[180ms] hover:border-accent/40"
          >
            {connected === false ? "Connect Instagram" : "Reconnect / change account"}
          </Link>
        </div>
        {refreshStatus && <p className="mt-2 text-xs text-muted">{refreshStatus}</p>}
      </div>

      <div className={CARD}>
        <h3 className="font-serif text-lg font-medium text-text">Data</h3>
        <p className="mt-1 text-xs text-muted">
          Manually log a snapshot of your follower count and post metrics — the same collection
          run that Best Time, Forecast, and AI Insights are built from.
        </p>

        <button
          type="button"
          onClick={handleCollect}
          disabled={collecting}
          className="mt-4 rounded-lg border border-border px-3 py-2 text-sm font-medium text-text transition-colors duration-[180ms] hover:border-accent/40 disabled:opacity-50"
        >
          {collecting ? "Collecting…" : "Collect snapshot now"}
        </button>

        {collectError && <p className="mt-2 text-xs text-red-400">{collectError}</p>}
        {lastSnapshot && (
          <p className="mt-2 text-xs text-muted">
            Snapshot taken {formatTimestamp(lastSnapshot.taken_at)} — {lastSnapshot.followers_count}{" "}
            followers, {lastSnapshot.media_count} posts.
          </p>
        )}
      </div>
    </div>
  );
}
