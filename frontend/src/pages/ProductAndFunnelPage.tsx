import React, { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";
import { MetricStrip, PageHeader, PaginationBar, Panel, StatusBadge, TabBar } from "../components/UiPrimitives";

export const ProductAndFunnelPage: React.FC = () => {
  const [tab, setTab] = useState("catalog");
  const [prodData, setProdData] = useState<any>(null);
  const [lifecycleData, setLifecycleData] = useState<any>(null);
  const [returnsData, setReturnsData] = useState<any>(null);
  const [returnMl, setReturnMl] = useState<any>(null);
  const [funnelData, setFunnelData] = useState<any>(null);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("ALL");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const pageSize = 15;

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [p, lc, ret, retPred, f] = await Promise.all([
        apiRequest("/analytics/products"),
        apiRequest("/analytics/lifecycle"),
        apiRequest("/analytics/returns"),
        apiRequest("/intelligence/return-prediction"),
        apiRequest("/analytics/cart-funnel"),
      ]);
      setProdData(p);
      setLifecycleData(lc);
      setReturnsData(ret);
      setReturnMl(retPred);
      setFunnelData(f);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load merchandising analytics");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState label="Analyzing catalog performance, lifecycle stages, and return risk..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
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
          </>
        }
      />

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
                    <th className="px-4 py-2 text-right">Stock</th>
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
                      <td className="px-4 py-2 text-right tabular-nums">{p.stock_on_hand}</td>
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
        </div>
      )}
    </div>
  );
};
