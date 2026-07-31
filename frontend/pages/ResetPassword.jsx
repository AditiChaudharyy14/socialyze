import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { postResetPassword } from "../lib/api.js";

// Reached via the link ForgotPassword.jsx builds (?token=...) - see that
// page and backend/app/routers/auth.py for why the token arrives this way
// instead of through a real emailed link.
export default function ResetPassword() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const navigate = useNavigate();

  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [done, setDone] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);

    if (password !== confirmPassword) {
      setError("Passwords don't match.");
      return;
    }

    setSubmitting(true);
    try {
      await postResetPassword(token, password);
      setDone(true);
      setTimeout(() => navigate("/login"), 2000);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-bg p-4">
      <div className="w-full max-w-sm rounded-2xl border border-border bg-surface/60 p-8 shadow-2xl shadow-black/30 backdrop-blur-xl">
        <h1 className="text-center font-serif text-3xl font-medium tracking-wide text-text">
          Socialyze
        </h1>
        <p className="mt-2 text-center text-sm text-muted">Choose a new password</p>

        {!token && (
          <p className="mt-8 text-center text-sm text-red-400">
            This link is missing its reset token. Request a new one from the{" "}
            <Link to="/forgot-password" className="font-medium text-accent hover:underline">
              forgot password
            </Link>{" "}
            page.
          </p>
        )}

        {token && done && (
          <p className="mt-8 text-center text-sm text-text">
            Password updated. Redirecting you to log in…
          </p>
        )}

        {token && !done && (
          <form onSubmit={handleSubmit} className="mt-8 flex flex-col gap-4">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="password" className="text-sm font-medium text-muted">
                New password
              </label>
              <input
                id="password"
                type="password"
                autoComplete="new-password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="rounded-lg border border-border bg-bg/60 px-3 py-2 text-sm text-text outline-none transition-colors duration-[180ms] placeholder:text-muted/60 focus:border-accent"
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="confirmPassword" className="text-sm font-medium text-muted">
                Confirm new password
              </label>
              <input
                id="confirmPassword"
                type="password"
                autoComplete="new-password"
                required
                minLength={8}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="••••••••"
                className="rounded-lg border border-border bg-bg/60 px-3 py-2 text-sm text-text outline-none transition-colors duration-[180ms] placeholder:text-muted/60 focus:border-accent"
              />
            </div>

            {error && <p className="text-sm text-red-400">{error}</p>}

            <button
              type="submit"
              disabled={submitting}
              className="mt-2 rounded-lg bg-accent px-3 py-2 text-sm font-medium text-bg transition-opacity duration-[180ms] hover:opacity-90 disabled:opacity-50"
            >
              {submitting ? "Updating…" : "Update password"}
            </button>
          </form>
        )}

        <p className="mt-6 text-center text-sm text-muted">
          <Link to="/login" className="font-medium text-accent hover:underline">
            Back to log in
          </Link>
        </p>
      </div>
    </div>
  );
}
