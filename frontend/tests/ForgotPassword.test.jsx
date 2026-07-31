import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import ForgotPassword from "../pages/ForgotPassword.jsx";

function renderPage() {
  return render(
    <MemoryRouter>
      <ForgotPassword />
    </MemoryRouter>
  );
}

describe("ForgotPassword page", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("mounts without error and renders the request form", () => {
    renderPage();

    expect(screen.getByRole("heading", { name: /socialyze/i })).toBeInTheDocument();
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /send reset link/i })).toBeInTheDocument();
  });

  it("shows the dev reset link once the backend responds with a reset_token", async () => {
    fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        message: "If that email is registered, a password reset link has been sent.",
        reset_token: "fake-token-123",
      }),
    });

    renderPage();
    fireEvent.change(screen.getByLabelText(/email/i), { target: { value: "user@example.com" } });
    fireEvent.click(screen.getByRole("button", { name: /send reset link/i }));

    await waitFor(() => {
      expect(screen.getByRole("link", { name: /continue to reset password/i })).toBeInTheDocument();
    });
    expect(screen.getByRole("link", { name: /continue to reset password/i })).toHaveAttribute(
      "href",
      "/reset-password?token=fake-token-123"
    );
  });
});
