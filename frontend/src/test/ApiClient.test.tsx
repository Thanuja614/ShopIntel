import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { apiRequest, clearStoredTokens, getStoredToken, setStoredTokens } from "../api/client";
import { PaginationBar } from "../components/UiPrimitives";

describe("ShopIntel API Client and Pagination Boundary Coverage", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("manages access and refresh tokens in localStorage", () => {
    expect(getStoredToken()).toBeNull();
    setStoredTokens("acc-123", "ref-456");
    expect(getStoredToken()).toBe("acc-123");
    expect(localStorage.getItem("shopintel_refresh_token")).toBe("ref-456");
    clearStoredTokens();
    expect(getStoredToken()).toBeNull();
  });

  it("injects Authorization header and surfaces structured backend errors", async () => {
    setStoredTokens("jwt-token-xyz");
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ status: "ready" }),
    });
    vi.stubGlobal("fetch", fetchMock);

    const data = await apiRequest<{ status: string }>("/health/ready");
    expect(data.status).toBe("ready");
    const [, opts] = fetchMock.mock.calls[0];
    const headers = opts.headers as Headers;
    expect(headers.get("Authorization")).toBe("Bearer jwt-token-xyz");
    expect(headers.get("Content-Type")).toBe("application/json");

    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 422,
        json: async () => ({ error: { message: "Insufficient stock for SKU-01" } }),
      }),
    );
    await expect(apiRequest("/commerce/orders", { method: "POST", body: "{}" })).rejects.toThrow(
      "Insufficient stock for SKU-01",
    );
  });

  it("handles empty and boundary PaginationBar states cleanly", () => {
    render(<PaginationBar page={1} pageSize={10} total={0} onPageChange={() => {}} />);
    expect(screen.getByText(/Showing 0–0 of 0/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Prev/i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /Next/i })).toBeDisabled();
  });
});
