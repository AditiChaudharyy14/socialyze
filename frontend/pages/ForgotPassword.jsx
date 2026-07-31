import { useState } from "react";
import { Link } from "react-router-dom";
import { postForgotPassword } from "../lib/api.js";

// This project has no email delivery configured (see backend/app/routers/auth.py),
// so POST /auth/forgot-password can't actually send a reset email - it hands the
// reset token back in the response instead. That's a simplification for this
// project's scope only: a real product must never expose the token this way,
// since anyone who knows an account's email could then reset its password.
export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const body = await postForgotPassword(email);
      setResult(body);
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
        <p className="mt-2 text-center text-sm text-muted">Reset your password</p>

        {result ? (
          <div className="mt-8 flex flex-col gap-4">
            <p className="text-sm text-text">{result.message}</p>

            {result.reset_token && (
              <div className="rounded-lg border border-border bg-bg/60 p-4">
                <p className="text-xs text-muted">
                  This project doesn't send real emails, so here's the reset link a real
                  email would have contained:
                </p>
                <Link
                  to={`/reset-password?token=${encodeURIComponent(result.reset_token)}`}
                  className="mt-2 block break-all text-sm font-medium text-accent hover:underline"
                >
                  Continue to reset password
                </Link>
              </div>
            )}
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="mt-8 flex flex-col gap-4">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="email" className="text-sm font-medium text-muted">
                Email
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="rounded-lg border border-border bg-bg/60 px-3 py-2 text-sm text-text outline-none transition-colors duration-[180ms] placeholder:text-muted/60 focus:border-accent"
              />
            </div>

            {error && <p className="text-sm text-red-400">{error}</p>}

            <button
              type="submit"
              disabled={submitting}
              className="mt-2 rounded-lg bg-accent px-3 py-2 text-sm font-medium text-bg transition-opacity duration-[180ms] hover:opacity-90 disabled:opacity-50"
            >
              {submitting ? "Sending…" : "Send reset link"}
            </button>
          </form>
        )}

        <p className="mt-6 text-center text-sm text-muted">
          Remembered your password?{" "}
          <Link to="/login" className="font-medium text-accent hover:underline">
            Log in
          </Link>
        </p>
      </div>
    </div>
  );
}
