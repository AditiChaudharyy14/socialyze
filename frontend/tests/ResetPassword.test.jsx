import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import ResetPassword from "../pages/ResetPassword.jsx";

function renderPage(initialEntry) {
  return render(
    <MemoryRouter initialEntries={[initialEntry]}>
      <ResetPassword />
    </MemoryRouter>
  );
}

describe("ResetPassword page", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("prompts for a new password when a token is present in the URL", () => {
    renderPage("/reset-password?token=fake-token-123");

    expect(screen.getByRole("heading", { name: /socialyze/i })).toBeInTheDocument();
    expect(screen.getByLabelText(/^new password$/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/confirm new password/i)).toBeInTheDocument();
  });

  it("shows an error instead of a form when the link has no token", () => {
    renderPage("/reset-password");

    expect(screen.getByText(/missing its reset token/i)).toBeInTheDocument();
    expect(screen.queryByLabelText(/^new password$/i)).not.toBeInTheDocument();
  });

  it("rejects submission when the two password fields don't match", async () => {
    renderPage("/reset-password?token=fake-token-123");

    fireEvent.change(screen.getByLabelText(/^new password$/i), { target: { value: "password123" } });
    fireEvent.change(screen.getByLabelText(/confirm new password/i), {
      target: { value: "different456" },
    });
    fireEvent.click(screen.getByRole("button", { name: /update password/i }));

    expect(await screen.findByText(/don't match/i)).toBeInTheDocument();
    expect(fetch).not.toHaveBeenCalled();
  });

  it("submits the token and new password, then shows a confirmation", async () => {
    fetch.mockResolvedValueOnce({
      ok: true,
      json: async () => ({ message: "Password updated successfully" }),
    });

    renderPage("/reset-password?token=fake-token-123");

    fireEvent.change(screen.getByLabelText(/^new password$/i), { target: { value: "password123" } });
    fireEvent.change(screen.getByLabelText(/confirm new password/i), {
      target: { value: "password123" },
    });
    fireEvent.click(screen.getByRole("button", { name: /update password/i }));

    await waitFor(() => {
      expect(screen.getByText(/password updated/i)).toBeInTheDocument();
    });

    const [, options] = fetch.mock.calls[0];
    expect(JSON.parse(options.body)).toEqual({ token: "fake-token-123", new_password: "password123" });
  });
});
