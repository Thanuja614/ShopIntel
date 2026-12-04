import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import App from "../App";
import { ConfirmDialog, MetricStrip, PaginationBar } from "../components/UiPrimitives";
import { AuthProvider } from "../context/AuthContext";
import { LoginPage, RegisterPage } from "../pages/AuthPages";

describe("ShopIntel Enterprise Frontend", () => {
  it("renders landing page brand and expanded modules", () => {
    render(<App />);
    expect(screen.getAllByText(/ShopIntel/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Smart Pricing & Competitor Intelligence/i)).toBeInTheDocument();
    expect(screen.getByText(/Product Lifecycle, Returns & Fraud Signals/i)).toBeInTheDocument();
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

  it("renders metric strip, pagination, and confirmation dialog interactions", () => {
    const onConfirm = vi.fn();
    const onPage = vi.fn();
    render(
      <div>
        <MetricStrip items={[{ label: "Net Revenue", value: "$12,400", delta: 4.2 }]} />
        <PaginationBar page={1} pageSize={10} total={25} onPageChange={onPage} />
        <ConfirmDialog
          open={true}
          title="Confirm Action"
          description="Proceed with restock?"
          confirmLabel="Approve"
          onConfirm={onConfirm}
          onCancel={() => {}}
        />
      </div>,
    );
    expect(screen.getByText("$12,400")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Next/i }));
    expect(onPage).toHaveBeenCalledWith(2);
    fireEvent.click(screen.getByRole("button", { name: /Approve/i }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
  });
});
