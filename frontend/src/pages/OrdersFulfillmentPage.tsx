import React, { useCallback, useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";
import { ConfirmDialog, MetricStrip, PageHeader, PaginationBar, Panel, StatusBadge, TabBar } from "../components/UiPrimitives";

export const OrdersFulfillmentPage: React.FC = () => {
  const [tab, setTab] = useState("orders");
  const [orders, setOrders] = useState<any[]>([]);
  const [totalOrders, setTotalOrders] = useState(0);
  const [payments, setPayments] = useState<any[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);
  const [selectedOrder, setSelectedOrder] = useState<any>(null);
  const [returnTarget, setReturnTarget] = useState<{ orderId: number; itemId: number; name: string } | null>(null);
  const [returnReason, setReturnReason] = useState("Defective / Damaged");
  const [statusMsg, setStatusMsg] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const pageSize = 20;

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const qs = new URLSearchParams({ page: String(page), page_size: String(pageSize) });
      if (statusFilter) qs.set("status", statusFilter);
      const [ordRes, payRes] = await Promise.all([
        apiRequest<{ items: any[]; total: number }>(`/commerce/orders?${qs.toString()}`),
        apiRequest<any[]>("/commerce/payments?limit=100"),
      ]);
      setOrders(ordRes.items);
      setTotalOrders(ordRes.total);
      setPayments(payRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load orders and payments");
    } finally {
      setLoading(false);
    }
  }, [page, statusFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const changeOrderStatus = async (orderId: number, status: string) => {
    const updated = await apiRequest(`/commerce/orders/${orderId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    setSelectedOrder(updated);
    setStatusMsg(`Updated order #${orderId} status to ${status}.`);
    void load();
  };

  const confirmReturn = async () => {
    if (!returnTarget) return;
    const updated = await apiRequest(`/commerce/orders/${returnTarget.orderId}/return`, {
      method: "POST",
      body: JSON.stringify({ order_item_id: returnTarget.itemId, reason: returnReason, restock: true }),
    });
    setSelectedOrder(updated);
    setStatusMsg(`Processed return + restock for ${returnTarget.name}.`);
    setReturnTarget(null);
    void load();
  };

  if (loading) return <LoadingState label="Loading order ledger and payment transactions..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  const pageRevenue = orders.reduce((acc, o) => acc + Number(o.total_amount || 0), 0);
  const failedPayments = payments.filter((p) => p.status !== "succeeded").length;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Orders, Fulfillment & Payments Ledger"
        subtitle="Inspect order line items, update fulfillment status, process restocked returns, and audit payment settlements."
        actions={
          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="rounded border border-slate-300 bg-white px-2.5 py-1 text-xs"
          >
            <option value="">All Statuses</option>
            <option value="completed">Completed</option>
            <option value="shipped">Shipped</option>
            <option value="processing">Processing</option>
            <option value="refunded">Refunded</option>
          </select>
        }
      />

      {statusMsg && (
        <div className="rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
          {statusMsg}
        </div>
      )}

      <MetricStrip
        items={[
          { label: "Total Orders", value: totalOrders.toLocaleString() },
          { label: "Current Page Volume", value: `$${pageRevenue.toLocaleString(undefined, { maximumFractionDigits: 2 })}` },
          { label: "Payment Records", value: String(payments.length) },
          { label: "Failed Settlements", value: String(failedPayments) },
        ]}
      />

      <TabBar
        active={tab}
        onChange={setTab}
        tabs={[
          { key: "orders", label: "Order Fulfillment", badge: totalOrders },
          { key: "payments", label: "Payment Transactions", badge: payments.length },
        ]}
      />

      {tab === "orders" && (
        <Panel title="Order Ledger" noPadding>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Order #</th>
                  <th className="px-4 py-2">Customer</th>
                  <th className="px-4 py-2">Channel</th>
                  <th className="px-4 py-2">Status</th>
                  <th className="px-4 py-2 text-right">Discount</th>
                  <th className="px-4 py-2 text-right">Total</th>
                  <th className="px-4 py-2">Action</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((o) => (
                  <tr key={o.id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="px-4 py-2 font-mono text-[11px] text-slate-700">{o.order_number}</td>
                    <td className="px-4 py-2 font-medium text-slate-900">{o.customer_name || `#${o.customer_id}`}</td>
                    <td className="px-4 py-2 capitalize text-slate-600">{o.channel.replace("_", " ")}</td>
                    <td className="px-4 py-2">
                      <StatusBadge
                        tone={o.status === "refunded" ? "danger" : o.status === "shipped" ? "info" : "success"}
                      >
                        {o.status}
                      </StatusBadge>
                    </td>
                    <td className="px-4 py-2 text-right tabular-nums">${o.discount_amount}</td>
                    <td className="px-4 py-2 text-right font-semibold tabular-nums">${o.total_amount}</td>
                    <td className="px-4 py-2">
                      <button
                        type="button"
                        onClick={() => setSelectedOrder(o)}
                        className="text-blue-600 hover:underline"
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar page={page} pageSize={pageSize} total={totalOrders} onPageChange={setPage} />
        </Panel>
      )}

      {tab === "payments" && (
        <Panel title="Payment Transaction Settlements" noPadding>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Order #</th>
                  <th className="px-4 py-2">Method</th>
                  <th className="px-4 py-2">Provider</th>
                  <th className="px-4 py-2">Status</th>
                  <th className="px-4 py-2 text-right">Amount</th>
                </tr>
              </thead>
              <tbody>
                {payments.slice(0, 30).map((p) => (
                  <tr key={p.id} className="border-b border-slate-100">
                    <td className="px-4 py-2 font-mono text-[11px] text-slate-700">{p.order_number}</td>
                    <td className="px-4 py-2 capitalize text-slate-700">{p.payment_method.replace("_", " ")}</td>
                    <td className="px-4 py-2 capitalize text-slate-600">{p.provider}</td>
                    <td className="px-4 py-2">
                      <StatusBadge tone={p.status === "succeeded" ? "success" : "danger"}>{p.status}</StatusBadge>
                    </td>
                    <td className="px-4 py-2 text-right font-semibold tabular-nums">${p.amount}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      {selectedOrder && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/45 p-4" role="dialog" aria-modal="true">
          <div className="max-h-[85vh] w-full max-w-2xl overflow-y-auto rounded-md border border-slate-200 bg-white p-5 shadow-lg">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <div>
                <h3 className="text-sm font-semibold text-slate-900">{selectedOrder.order_number}</h3>
                <p className="text-[11px] text-slate-500">
                  {selectedOrder.customer_name} · Total ${selectedOrder.total_amount}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <select
                  value={selectedOrder.status}
                  onChange={(e) => void changeOrderStatus(selectedOrder.id, e.target.value)}
                  className="rounded border border-slate-300 px-2 py-1 text-xs"
                >
                  <option value="processing">processing</option>
                  <option value="shipped">shipped</option>
                  <option value="completed">completed</option>
                  <option value="refunded">refunded</option>
                </select>
                <button
                  type="button"
                  onClick={() => setSelectedOrder(null)}
                  className="rounded border border-slate-200 px-2.5 py-1 text-xs text-slate-600"
                >
                  Close
                </button>
              </div>
            </div>

            <div className="mt-3 flex items-center justify-between text-xs">
              <span className="font-medium text-slate-600">Default Return Reason:</span>
              <select
                value={returnReason}
                onChange={(e) => setReturnReason(e.target.value)}
                className="rounded border border-slate-300 px-2 py-1 text-xs"
              >
                <option value="Defective / Damaged">Defective / Damaged</option>
                <option value="Size/Spec Mismatch">Size/Spec Mismatch</option>
                <option value="Not As Described">Not As Described</option>
                <option value="Arrived Late">Arrived Late</option>
              </select>
            </div>

            <table className="mt-3 w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-[11px] text-slate-500">
                  <th className="py-2">Product</th>
                  <th className="py-2 text-right">Qty</th>
                  <th className="py-2 text-right">Line Total</th>
                  <th className="py-2 text-right">Return</th>
                </tr>
              </thead>
              <tbody>
                {selectedOrder.items.map((it: any) => (
                  <tr key={it.id} className="border-b border-slate-100">
                    <td className="py-2 font-medium text-slate-900">{it.product_name || `SKU #${it.product_id}`}</td>
                    <td className="py-2 text-right tabular-nums">{it.quantity}</td>
                    <td className="py-2 text-right tabular-nums">${it.line_total}</td>
                    <td className="py-2 text-right">
                      {it.is_returned ? (
                        <StatusBadge tone="danger">Returned</StatusBadge>
                      ) : (
                        <button
                          type="button"
                          onClick={() =>
                            setReturnTarget({
                              orderId: selectedOrder.id,
                              itemId: it.id,
                              name: it.product_name || `Item #${it.id}`,
                            })
                          }
                          className="text-rose-600 hover:underline"
                        >
                          Process Return
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={returnTarget !== null}
        title="Confirm Item Return & Restock"
        description={
          returnTarget
            ? `Mark '${returnTarget.name}' as returned (${returnReason}) and restore stock to inventory?`
            : ""
        }
        confirmLabel="Confirm Return"
        tone="danger"
        onConfirm={() => void confirmReturn()}
        onCancel={() => setReturnTarget(null)}
      />
    </div>
  );
};
