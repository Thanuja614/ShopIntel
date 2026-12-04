import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import App from "../App";
import { AuthProvider } from "../context/AuthContext";
import { LoginPage, RegisterPage } from "../pages/AuthPages";

describe("ShopIntel Frontend", () => {
  it("renders landing page brand and capabilities", () => {
    render(<App />);
    expect(screen.getAllByText(/ShopIntel/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Multi-Model Sales Forecasting/i)).toBeInTheDocument();
    expect(screen.getByText(/RFM & Churn Intelligence/i)).toBeInTheDocument();
  });

  it("renders login page with demo account buttons", () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </AuthProvider>,
    );
    expect(screen.getByText(/Sign in to ShopIntel/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Business Owner/i })).toBeInTheDocument();
  });

  it("renders registration page with role selector", () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <RegisterPage />
        </MemoryRouter>
      </AuthProvider>,
    );
    expect(screen.getByText(/Create ShopIntel Account/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Create Account/i })).toBeInTheDocument();
  });
});
