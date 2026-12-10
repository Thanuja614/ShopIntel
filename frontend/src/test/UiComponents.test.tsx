import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { EmptyState, ErrorState, KpiCard, LoadingState } from "../components/DataState";
import { ConfirmDialog, PageHeader, Panel, StatusBadge, TabBar } from "../components/UiPrimitives";

describe("ShopIntel UI Primitives and DataState Components", () => {
  it("renders PageHeader, Panel, StatusBadge, and TabBar interactions", () => {
    const onTabChange = vi.fn();
    render(
      <div>
        <PageHeader
          title="Revenue Operations"
          subtitle="Daily invoice and return reconciliation"
          actions={<button type="button">Export</button>}
        />
        <Panel title="SKU Summary" subtitle="Top movers">
          <StatusBadge tone="success">Healthy Margin</StatusBadge>
        </Panel>
        <TabBar
          active="overview"
          onChange={onTabChange}
          tabs={[
            { key: "overview", label: "Overview" },
            { key: "alerts", label: "Alerts", badge: 3 },
          ]}
        />
      </div>,
    );

    expect(screen.getByText("Revenue Operations")).toBeInTheDocument();
    expect(screen.getByText("Daily invoice and return reconciliation")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Export" })).toBeInTheDocument();
    expect(screen.getByText("Healthy Margin")).toBeInTheDocument();
    expect(screen.getByText("3")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Alerts/i }));
    expect(onTabChange).toHaveBeenCalledWith("alerts");
  });

  it("renders LoadingState, EmptyState, ErrorState retry, and KpiCard deltas", () => {
    const onRetry = vi.fn();
    render(
      <div>
        <LoadingState label="Training models..." />
        <EmptyState title="No Forecasts" description="Upload orders to unlock forecasting." />
        <ErrorState message="Backend unavailable" onRetry={onRetry} />
        <KpiCard label="Net Margin" value="38.4%" sublabel="Past 30d" delta={2.5} />
        <KpiCard label="Refund Rate" value="4.1%" delta={-1.2} />
      </div>,
    );

    expect(screen.getByText("Training models...")).toBeInTheDocument();
    expect(screen.getByText("No Forecasts")).toBeInTheDocument();
    expect(screen.getByText("Backend unavailable")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(onRetry).toHaveBeenCalledTimes(1);

    expect(screen.getByText("+2.5%")).toBeInTheDocument();
    expect(screen.getByText("-1.2%")).toBeInTheDocument();
  });

  it("handles ConfirmDialog closed and cancel state", () => {
    const onConfirm = vi.fn();
    const onCancel = vi.fn();

    const { rerender } = render(
      <ConfirmDialog
        open={false}
        title="Hidden Dialog"
        description="Should not mount"
        onConfirm={onConfirm}
        onCancel={onCancel}
      />,
    );
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    rerender(
      <ConfirmDialog
        open={true}
        title="Archive SKU"
        description="Confirm archiving SKU-001"
        tone="danger"
        confirmLabel="Archive"
        onConfirm={onConfirm}
        onCancel={onCancel}
      />,
    );
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(onCancel).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole("button", { name: "Archive" }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
  });
});
