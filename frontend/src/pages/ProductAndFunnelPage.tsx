import React, { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";
import {
  ConfirmDialog,
  MetricStrip,
  PageHeader,
  PaginationBar,
  Panel,
  StatusBadge,
  TabBar,
} from "../components/UiPrimitives";

export const ProductAndFunnelPage: React.FC = () => {
  const [tab, setTab] = useState("catalog");
  const [prodData, setProdData] = useState<any>(null);
  const [lifecycleData, setLifecycleData] = useState<any>(null);
  const [returnsData, setReturnsData] = useState<any>(null);
  const [returnMl, setReturnMl] = useState<any>(null);
  const [funnelData, setFunnelData] = useState<any>(null);
  const [cartRecovery, setCartRecovery] = useState<any>(null);
  const [categoriesList, setCategoriesList] = useState<Array<{ id: number; name: string }>>([]);
  const [movements, setMovements] = useState<any[]>([]);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("ALL");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [banner, setBanner] = useState("");

  // Create Product modal state
  const [createOpen, setCreateOpen] = useState(false);
  const [newSku, setNewSku] = useState("");
  const [newName, setNewName] = useState("");
  const [newCatId, setNewCatId] = useState<number | "">("");
  const [newUnitPrice, setNewUnitPrice] = useState("49.99");
  const [newCostPrice, setNewCostPrice] = useState("22.00");
  const [newInitStock, setNewInitStock] = useState("60");
  const [newReorderPt, setNewReorderPt] = useState("15");

  // Edit Price & History modal state
  const [selectedProduct, setSelectedProduct] = useState<any>(null);
  const [editUnitPrice, setEditUnitPrice] = useState("");
  const [editCostPrice, setEditCostPrice] = useState("");
  const [priceHistory, setPriceHistory] = useState<any[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [archiveTarget, setArchiveTarget] = useState<any>(null);

  const pageSize = 15;

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [p, lc, ret, retPred, f, recov, cats, movs] = await Promise.all([
        apiRequest("/analytics/products"),
        apiRequest("/analytics/lifecycle"),
        apiRequest("/analytics/returns"),
        apiRequest("/intelligence/return-prediction"),
        apiRequest("/analytics/cart-funnel"),
        apiRequest("/analytics/cart-recovery"),
        apiRequest<Array<{ id: number; name: string }>>("/catalog/categories"),
        apiRequest<any[]>("/catalog/inventory/movements?limit=120"),
      ]);
      setProdData(p);
      setLifecycleData(lc);
      setReturnsData(ret);
      setReturnMl(retPred);
      setFunnelData(f);
      setCartRecovery(recov);
      setCategoriesList(cats);
      setMovements(movs);
      if (cats.length > 0 && newCatId === "") {
        setNewCatId(cats[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load merchandising analytics");
    } finally {
      setLoading(false);
    }
  }, [newCatId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleCreateProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCatId) return;
    setError("");
    try {
      const created = await apiRequest<any>("/catalog/products", {
        method: "POST",
        body: JSON.stringify({
          sku: newSku.trim(),
          name: newName.trim(),
          category_id: Number(newCatId),
          unit_price: Number(newUnitPrice),
          cost_price: Number(newCostPrice),
          initial_stock: Number(newInitStock),
          reorder_point: Number(newReorderPt),
        }),
      });
      setCreateOpen(false);
      setNewSku("");
      setNewName("");
      setBanner(`Created SKU ${created.sku} (${created.name}) with ${created.stock_on_hand} units in stock.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create product SKU");
    }
  };

  const openPriceModal = async (product: any) => {
    setSelectedProduct(product);
    setEditUnitPrice(String(product.unit_price ?? 0));
    setEditCostPrice(String(product.cost_price ?? 0));
    setHistoryLoading(true);
    try {
      const hist = await apiRequest<any[]>(`/catalog/products/${product.product_id}/price-history`);
      setPriceHistory(hist);
    } catch {
      setPriceHistory([]);
    } finally {
      setHistoryLoading(false);
    }
  };

  const handleUpdatePrice = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProduct) return;
    setError("");
    try {
      await apiRequest(`/catalog/products/${selectedProduct.product_id}`, {
        method: "PATCH",
        body: JSON.stringify({
          unit_price: Number(editUnitPrice),
          cost_price: Number(editCostPrice),
        }),
      });
      setBanner(`Updated pricing for ${selectedProduct.sku} to $${Number(editUnitPrice).toFixed(2)}.`);
      setSelectedProduct(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update product pricing");
    }
  };

  const handleArchiveProduct = async () => {
    if (!archiveTarget) return;
    const target = archiveTarget;
    setArchiveTarget(null);
    setError("");
    try {
      const res = await apiRequest<{ message: string }>(`/catalog/products/${target.product_id}`, {
        method: "DELETE",
      });
      setBanner(res.message);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to archive SKU");
    }
  };

  if (loading) return <LoadingState label="Analyzing catalog performance, lifecycle stages, and return risk..." />;
  if (error && !prodData) return <ErrorState message={error} onRetry={load} />;
  if (!prodData || !lifecycleData || !returnsData || !funnelData) return null;

  const categories: string[] = prodData.category_performance.map((c: any) => c.category);
  const filteredProds = prodData.products.filter(
    (p: any) =>
      (categoryFilter === "ALL" || p.category === categoryFilter) &&
      (p.name.toLowerCase().includes(search.toLowerCase()) || p.sku.toLowerCase().includes(search.toLowerCase())),
  );
  const pagedProds = filteredProds.slice((page - 1) * pageSize, page * pageSize);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Products, Lifecycle (PLM), Returns & Funnel"
        subtitle="SKU profitability, introduction-to-decline lifecycle tracking, return fraud signals, and checkout conversion."
        actions={
          <>
            <select
              value={categoryFilter}
              onChange={(e) => {
                setCategoryFilter(e.target.value);
                setPage(1);
              }}
              className="rounded border border-slate-300 bg-white px-2.5 py-1 text-xs"
            >
              <option value="ALL">All Categories</option>
              {categories.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
            <input
              type="search"
              placeholder="Search SKU or product..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              className="w-52 rounded border border-slate-300 bg-white px-2.5 py-1 text-xs"
            />
            <button
              type="button"
              onClick={() => setCreateOpen(true)}
              className="rounded bg-slate-900 px-3 py-1 text-xs font-semibold text-white hover:bg-slate-800"
            >
              + New SKU
            </button>
          </>
        }
      />

      {error && (
        <div className="rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">{error}</div>
      )}

      {banner && (
        <div className="rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">{banner}</div>
      )}

      <MetricStrip
        items={[
          {
            label: "Active Catalog SKUs",
            value: String(prodData.products.length),
            sublabel: `${lifecycleData.summary.growth_count} Growth · ${lifecycleData.summary.decline_count} Decline`,
          },
          {
            label: "Overall Return Rate",
            value: `${returnsData.summary.overall_return_rate_pct}%`,
            sublabel: `$${returnsData.summary.total_refund_amount.toLocaleString()} total refunds`,
          },
          {
            label: "Checkout Conversion",
            value: `${funnelData.summary.checkout_conversion_pct}%`,
            sublabel: `${funnelData.summary.abandonment_rate_pct}% cart abandonment`,
          },
          {
            label: "Return Fraud Signals",
            value: `${returnsData.summary.flagged_customers} Flagged`,
            sublabel: `ML Return MAE ${returnMl?.model_metrics?.mae_pct_points ?? 0} pts`,
          },
        ]}
      />

      <TabBar
        active={tab}
        onChange={(k) => {
          setTab(k);
          setPage(1);
        }}
        tabs={[
          { key: "catalog", label: "Performance Matrix" },
          { key: "lifecycle", label: "Product Lifecycle (PLM)" },
          { key: "returns", label: "Returns & Fraud Signals", badge: returnsData.summary.flagged_customers },
          { key: "funnel", label: "Cart & Checkout Funnel" },
          { key: "movements", label: "Inventory Ledger", badge: movements.length },
        ]}
      />

      {tab === "catalog" && (
        <div className="space-y-4">
          <Panel title="Category Revenue & Profit Contribution">
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={prodData.category_performance}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="category" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="revenue" fill="#1d4ed8" name="Revenue ($)" radius={[3, 3, 0, 0]} />
                  <Bar dataKey="profit" fill="#0f766e" name="Profit ($)" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Panel>

          <Panel title="SKU Performance Ledger" noPadding>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                    <th className="px-4 py-2">SKU</th>
                    <th className="px-4 py-2">Product</th>
                    <th className="px-4 py-2">Category</th>
                    <th className="px-4 py-2 text-right">Units</th>
                    <th className="px-4 py-2 text-right">Revenue</th>
                    <th className="px-4 py-2 text-right">Margin</th>
                    <th className="px-4 py-2 text-right">Conv %</th>
                    <th className="px-4 py-2 text-right">Return %</th>
                    <th className="px-4 py-2 text-right">Price</th>
                    <th className="px-4 py-2 text-right">Stock</th>
                    <th className="px-4 py-2 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {pagedProds.map((p: any) => (
                    <tr key={p.product_id} className="border-b border-slate-100 hover:bg-slate-50">
                      <td className="px-4 py-2 font-mono text-[11px] text-slate-500">{p.sku}</td>
                      <td className="px-4 py-2 font-medium text-slate-900">{p.name}</td>
                      <td className="px-4 py-2 text-slate-600">{p.category}</td>
                      <td className="px-4 py-2 text-right tabular-nums">{p.units_sold}</td>
                      <td className="px-4 py-2 text-right font-semibold tabular-nums">${p.revenue.toLocaleString()}</td>
                      <td className="px-4 py-2 text-right tabular-nums">{p.margin_pct}%</td>
                      <td className="px-4 py-2 text-right tabular-nums">{p.conversion_rate_pct}%</td>
                      <td className="px-4 py-2 text-right tabular-nums">{p.return_rate_pct}%</td>
                      <td className="px-4 py-2 text-right tabular-nums">${Number(p.unit_price ?? 0).toFixed(2)}</td>
                      <td className="px-4 py-2 text-right tabular-nums">{p.stock_on_hand}</td>
                      <td className="px-4 py-2 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => void openPriceModal(p)}
                            className="rounded border border-slate-300 px-2 py-0.5 text-[11px] font-medium text-slate-700 hover:bg-slate-100"
                          >
                            Price / History
                          </button>
                          <button
                            type="button"
                            onClick={() => setArchiveTarget(p)}
                            className="rounded border border-rose-200 px-2 py-0.5 text-[11px] font-medium text-rose-700 hover:bg-rose-50"
                          >
                            Archive
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <PaginationBar page={page} pageSize={pageSize} total={filteredProds.length} onPageChange={setPage} />
          </Panel>
        </div>
      )}

      {tab === "lifecycle" && (
        <div className="grid gap-4 lg:grid-cols-12">
          <Panel title="Lifecycle Stage Distribution" className="lg:col-span-4">
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={lifecycleData.stage_breakdown}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="stage" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="revenue" fill="#1d4ed8" name="Revenue ($)" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Panel>

          <Panel title="SKU Lifecycle Classification & Recommendations" className="lg:col-span-8" noPadding>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                    <th className="px-4 py-2">Product</th>
                    <th className="px-4 py-2">Stage</th>
                    <th className="px-4 py-2 text-right">45d Growth</th>
                    <th className="px-4 py-2">Recommended Action</th>
                  </tr>
                </thead>
                <tbody>
                  {lifecycleData.products.slice(0, 18).map((item: any) => (
                    <tr key={item.product_id} className="border-b border-slate-100">
                      <td className="px-4 py-2 font-medium text-slate-900">{item.name}</td>
                      <td className="px-4 py-2">
                        <StatusBadge
                          tone={
                            item.lifecycle_stage === "Growth"
                              ? "success"
                              : item.lifecycle_stage === "Decline"
                                ? "danger"
                                : item.lifecycle_stage === "Introduction"
                                  ? "info"
                                  : "neutral"
                          }
                        >
                          {item.lifecycle_stage}
                        </StatusBadge>
                      </td>
                      <td className="px-4 py-2 text-right tabular-nums">
                        {item.growth_pct >= 0 ? "+" : ""}
                        {item.growth_pct}%
                      </td>
                      <td className="px-4 py-2 text-slate-600">{item.recommended_action}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}

      {tab === "returns" && (
        <div className="grid gap-4 lg:grid-cols-12">
          <Panel title="Return Reasons & Refund Volume" className="lg:col-span-5" noPadding>
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Reason</th>
                  <th className="px-4 py-2 text-right">Units</th>
                  <th className="px-4 py-2 text-right">Share</th>
                  <th className="px-4 py-2 text-right">Refunded</th>
                </tr>
              </thead>
              <tbody>
                {returnsData.reason_breakdown.map((r: any) => (
                  <tr key={r.reason} className="border-b border-slate-100">
                    <td className="px-4 py-2 font-medium text-slate-900">{r.reason}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{r.returned_units}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{r.share_pct}%</td>
                    <td className="px-4 py-2 text-right font-semibold tabular-nums">${r.refund_amount}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>

          <Panel
            title="ML Return Rate Predictions & High-Velocity Accounts"
            subtitle={`RandomForestRegressor MAE: ${returnMl?.model_metrics?.mae_pct_points ?? 0} pct pts`}
            className="lg:col-span-7"
            noPadding
          >
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Customer / Entity</th>
                  <th className="px-4 py-2">Signal</th>
                  <th className="px-4 py-2 text-right">Return Rate</th>
                  <th className="px-4 py-2">Risk</th>
                </tr>
              </thead>
              <tbody>
                {returnsData.fraud_indicators.slice(0, 8).map((f: any) => (
                  <tr key={f.customer_id} className="border-b border-slate-100">
                    <td className="px-4 py-2 font-medium text-slate-900">{f.full_name}</td>
                    <td className="px-4 py-2 text-slate-600">{f.signal}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{f.return_rate_pct}%</td>
                    <td className="px-4 py-2">
                      <StatusBadge tone={f.risk_level === "High" ? "danger" : "warning"}>{f.risk_level}</StatusBadge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>
        </div>
      )}

      {tab === "funnel" && (
        <div className="grid gap-4 lg:grid-cols-2">
          <Panel title="Purchase Journey Funnel">
            <div className="space-y-3">
              {funnelData.funnel.map((step: any) => {
                const max = Math.max(...funnelData.funnel.map((s: any) => s.count), 1);
                const pct = Math.round((step.count / max) * 100);
                return (
                  <div key={step.stage}>
                    <div className="flex justify-between text-xs font-medium">
                      <span className="text-slate-700">{step.stage}</span>
                      <span className="tabular-nums text-slate-900">
                        {step.count} ({pct}%)
                      </span>
                    </div>
                    <div className="mt-1 h-2 w-full rounded bg-slate-100">
                      <div className="h-2 rounded bg-blue-600" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </Panel>

          <Panel title="Frequently Abandoned Products" noPadding>
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Product</th>
                  <th className="px-4 py-2 text-right">Abandon Events</th>
                </tr>
              </thead>
              <tbody>
                {funnelData.frequently_abandoned_products.map((p: any) => (
                  <tr key={p.product_id} className="border-b border-slate-100">
                    <td className="px-4 py-2 font-medium text-slate-900">{p.product_name}</td>
                    <td className="px-4 py-2 text-right font-semibold tabular-nums">{p.abandon_events}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>

          <Panel
            title="Stock-Validated Abandoned Cart Recovery Queue"
            subtitle={`Recoverable value $${Number(cartRecovery?.summary?.stock_backed_recoverable_value ?? 0).toLocaleString()} across ${cartRecovery?.summary?.abandoned_carts ?? 0} abandoned sessions`}
            className="lg:col-span-2"
            noPadding
          >
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                    <th className="px-4 py-2">Customer</th>
                    <th className="px-4 py-2">Drop-Off Stage</th>
                    <th className="px-4 py-2 text-right">Cart Value</th>
                    <th className="px-4 py-2 text-right">Offer</th>
                    <th className="px-4 py-2 text-right">Expected Lift</th>
                    <th className="px-4 py-2">Stock Status</th>
                  </tr>
                </thead>
                <tbody>
                  {(cartRecovery?.recovery_queue || []).slice(0, 12).map((item: any) => (
                    <tr key={item.cart_id} className="border-b border-slate-100">
                      <td className="px-4 py-2 font-medium text-slate-900">{item.customer_name}</td>
                      <td className="px-4 py-2 text-slate-600 capitalize">{item.abandoned_stage}</td>
                      <td className="px-4 py-2 text-right tabular-nums">${item.estimated_value.toFixed(2)}</td>
                      <td className="px-4 py-2 text-right tabular-nums">{item.suggested_incentive_pct}% off</td>
                      <td className="px-4 py-2 text-right font-semibold tabular-nums text-emerald-700">
                        ${item.projected_recovery_value.toFixed(2)}
                      </td>
                      <td className="px-4 py-2">
                        <StatusBadge tone={item.stock_ready ? "success" : "warning"}>
                          {item.stock_ready ? "Stock Ready" : "Low / Unverified"}
                        </StatusBadge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}

      {tab === "movements" && (
        <Panel
          title="Immutable Inventory Movement Ledger"
          subtitle="Audit-grade stock changes across initial stocking, order fulfillment, manual adjustments, and customer returns."
          noPadding
        >
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">SKU</th>
                  <th className="px-4 py-2">Product</th>
                  <th className="px-4 py-2 text-right">Qty Delta</th>
                  <th className="px-4 py-2">Reason</th>
                  <th className="px-4 py-2">Reference</th>
                  <th className="px-4 py-2 text-right">Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {movements.map((m: any) => (
                  <tr key={m.id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="px-4 py-2 font-mono text-[11px] text-slate-500">{m.sku}</td>
                    <td className="px-4 py-2 font-medium text-slate-900">{m.product_name}</td>
                    <td className="px-4 py-2 text-right tabular-nums">
                      <StatusBadge tone={m.change_qty >= 0 ? "success" : "danger"}>
                        {m.change_qty >= 0 ? `+${m.change_qty}` : m.change_qty}
                      </StatusBadge>
                    </td>
                    <td className="px-4 py-2 text-slate-700">{m.reason}</td>
                    <td className="px-4 py-2 font-mono text-[11px] text-slate-500">{m.reference_id || "—"}</td>
                    <td className="px-4 py-2 text-right text-slate-500">{new Date(m.created_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      {createOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <form
            onSubmit={handleCreateProduct}
            className="w-full max-w-md space-y-3 rounded border border-slate-200 bg-white p-5 shadow-lg"
          >
            <h3 className="text-sm font-semibold text-slate-900">Create Product SKU</h3>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <label className="mb-1 block font-medium text-slate-700">SKU Code</label>
                <input
                  required
                  value={newSku}
                  onChange={(e) => setNewSku(e.target.value)}
                  placeholder="SKU-NEW-001"
                  className="w-full rounded border border-slate-300 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-medium text-slate-700">Category</label>
                <select
                  required
                  value={newCatId}
                  onChange={(e) => setNewCatId(Number(e.target.value))}
                  className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5"
                >
                  {categoriesList.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="col-span-2">
                <label className="mb-1 block font-medium text-slate-700">Product Name</label>
                <input
                  required
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="Enterprise Analytics Wireless Scanner"
                  className="w-full rounded border border-slate-300 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-medium text-slate-700">Unit Price ($)</label>
                <input
                  type="number"
                  step="0.01"
                  required
                  value={newUnitPrice}
                  onChange={(e) => setNewUnitPrice(e.target.value)}
                  className="w-full rounded border border-slate-300 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-medium text-slate-700">Cost Price ($)</label>
                <input
                  type="number"
                  step="0.01"
                  required
                  value={newCostPrice}
                  onChange={(e) => setNewCostPrice(e.target.value)}
                  className="w-full rounded border border-slate-300 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-medium text-slate-700">Initial Stock</label>
                <input
                  type="number"
                  required
                  value={newInitStock}
                  onChange={(e) => setNewInitStock(e.target.value)}
                  className="w-full rounded border border-slate-300 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-medium text-slate-700">Reorder Point</label>
                <input
                  type="number"
                  required
                  value={newReorderPt}
                  onChange={(e) => setNewReorderPt(e.target.value)}
                  className="w-full rounded border border-slate-300 px-2.5 py-1.5"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setCreateOpen(false)}
                className="rounded border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="rounded bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
              >
                Create SKU
              </button>
            </div>
          </form>
        </div>
      )}

      {selectedProduct && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="w-full max-w-lg space-y-4 rounded border border-slate-200 bg-white p-5 shadow-lg">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-sm font-semibold text-slate-900">{selectedProduct.name}</h3>
                <p className="font-mono text-[11px] text-slate-500">SKU: {selectedProduct.sku}</p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedProduct(null)}
                className="text-xs text-slate-500 hover:text-slate-900"
              >
                Close
              </button>
            </div>

            <form onSubmit={handleUpdatePrice} className="grid grid-cols-2 gap-3 border-b border-slate-200 pb-4 text-xs">
              <div>
                <label className="mb-1 block font-medium text-slate-700">Unit Price ($)</label>
                <input
                  type="number"
                  step="0.01"
                  required
                  value={editUnitPrice}
                  onChange={(e) => setEditUnitPrice(e.target.value)}
                  className="w-full rounded border border-slate-300 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block font-medium text-slate-700">Cost Price ($)</label>
                <input
                  type="number"
                  step="0.01"
                  required
                  value={editCostPrice}
                  onChange={(e) => setEditCostPrice(e.target.value)}
                  className="w-full rounded border border-slate-300 px-2.5 py-1.5"
                />
              </div>
              <div className="col-span-2 flex justify-end">
                <button
                  type="submit"
                  className="rounded bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                >
                  Save Price Update
                </button>
              </div>
            </form>

            <div>
              <h4 className="mb-2 text-xs font-semibold text-slate-800">Recorded Price History</h4>
              {historyLoading ? (
                <p className="text-xs text-slate-500">Loading history...</p>
              ) : priceHistory.length === 0 ? (
                <p className="text-xs text-slate-500">No historical price changes recorded yet for this SKU.</p>
              ) : (
                <div className="max-h-44 overflow-y-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 text-[11px] text-slate-500">
                        <th className="py-1">Old</th>
                        <th className="py-1">New</th>
                        <th className="py-1">Reason</th>
                        <th className="py-1 text-right">Date</th>
                      </tr>
                    </thead>
                    <tbody>
                      {priceHistory.map((h: any) => (
                        <tr key={h.id} className="border-b border-slate-100">
                          <td className="py-1 tabular-nums">${Number(h.old_price).toFixed(2)}</td>
                          <td className="py-1 font-medium tabular-nums">${Number(h.new_price).toFixed(2)}</td>
                          <td className="py-1 text-slate-600">{h.change_reason || "manual_update"}</td>
                          <td className="py-1 text-right text-slate-500">
                            {new Date(h.recorded_at).toLocaleDateString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(archiveTarget)}
        title="Archive Product SKU"
        description={`Soft-archive ${archiveTarget?.sku ?? ""} (${archiveTarget?.name ?? ""})? Historical orders and ledger entries remain preserved.`}
        confirmLabel="Archive SKU"
        onConfirm={() => void handleArchiveProduct()}
        onCancel={() => setArchiveTarget(null)}
      />
    </div>
  );
};
