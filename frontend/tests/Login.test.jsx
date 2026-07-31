import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import Login from "../pages/Login.jsx";
import { AuthProvider } from "../src/AuthContext.jsx";

// AuthProvider only calls the API when a token already exists in
// localStorage (see AuthContext.jsx's refreshConnection effect) - a clean
// jsdom localStorage means this mounts with no network calls to mock.
function renderLoginPage() {
  return render(
    <MemoryRouter>
      <AuthProvider>
        <Login />
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("Login page", () => {
  it("mounts without error and renders the login form", () => {
    renderLoginPage();

    expect(screen.getByRole("heading", { name: /socialyze/i })).toBeInTheDocument();
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /log in/i })).toBeInTheDocument();
  });
});
