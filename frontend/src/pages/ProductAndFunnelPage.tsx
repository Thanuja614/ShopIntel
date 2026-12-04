import React, { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, KpiCard, LoadingState } from "../components/DataState";

interface ProductPerfResponse {
  products: Array<{
    product_id: number;
    sku: string;
    name: string;
    category: string;
    unit_price: number;
    units_sold: number;
    revenue: number;
    profit: number;
    margin_pct: number;
    conversion_rate_pct: number;
    return_rate_pct: number;
    stock_on_hand: number;
  }>;
  best_selling: Array<any>;
  least_performing: Array<any>;
  category_performance: Array<{ category: string; revenue: number; profit: number; units_sold: number }>;
}

interface CartFunnelResponse {
  summary: {
    total_carts: number;
    converted_carts: number;
    abandoned_carts: number;
    abandonment_rate_pct: number;
    checkout_conversion_pct: number;
    recoverable_revenue: number;
    failed_payments: number;
  };
  funnel: Array<{ stage: string; count: number }>;
  frequently_abandoned_products: Array<{ product_id: number; product_name: string; abandon_events: number }>;
}

export const ProductAndFunnelPage: React.FC = () => {
  const [prodData, setProdData] = useState<ProductPerfResponse | null>(null);
  const [funnelData, setFunnelData] = useState<CartFunnelResponse | null>(null);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [p, f] = await Promise.all([
        apiRequest<ProductPerfResponse>("/analytics/products"),
        apiRequest<CartFunnelResponse>("/analytics/cart-funnel"),
      ]);
      setProdData(p);
      setFunnelData(f);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load product analytics");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState label="Analyzing product performance and checkout funnel..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!prodData || !funnelData) return null;

  const filtered = prodData.products.filter(
    (p) =>
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      p.sku.toLowerCase().includes(search.toLowerCase()) ||
      p.category.toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Product Performance &amp; Cart Funnel</h1>
        <p className="mt-1 text-sm text-slate-500">
          SKU profitability, category contribution, return rates, and checkout abandonment diagnostics.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          label="Cart Abandonment Rate"
          value={`${funnelData.summary.abandonment_rate_pct}%`}
          sublabel={`${funnelData.summary.abandoned_carts} abandoned carts`}
        />
        <KpiCard
          label="Checkout Conversion"
          value={`${funnelData.summary.checkout_conversion_pct}%`}
          sublabel={`${funnelData.summary.converted_carts} converted carts`}
        />
        <KpiCard
          label="Recoverable Cart Value"
          value={`$${funnelData.summary.recoverable_revenue.toLocaleString()}`}
        />
        <KpiCard
          label="Failed Payment Events"
          value={String(funnelData.summary.failed_payments)}
          sublabel="Requires payment gateway retry"
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Category Revenue vs Profit</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={prodData.category_performance}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="category" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="revenue" fill="#2563eb" name="Revenue ($)" radius={[4, 4, 0, 0]} />
                <Bar dataKey="profit" fill="#0d9488" name="Profit ($)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Customer Purchase Journey Funnel</h2>
          <div className="mt-4 space-y-3">
            {funnelData.funnel.map((step) => {
              const max = Math.max(...funnelData.funnel.map((s) => s.count), 1);
              const pct = Math.round((step.count / max) * 100);
              return (
                <div key={step.stage}>
                  <div className="flex justify-between text-xs font-medium">
                    <span className="text-slate-700">{step.stage}</span>
                    <span className="tabular-nums text-slate-900">
                      {step.count} ({pct}%)
                    </span>
                  </div>
                  <div className="mt-1 h-2.5 w-full rounded-full bg-slate-100">
                    <div className="h-2.5 rounded-full bg-blue-600" style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-semibold text-slate-900">Catalog Performance Matrix</h2>
          <input
            type="search"
            placeholder="Search SKU, name, or category..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-64 rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
          />
        </div>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2">SKU</th>
                <th className="py-2">Product</th>
                <th className="py-2">Category</th>
                <th className="py-2">Units Sold</th>
                <th className="py-2">Revenue</th>
                <th className="py-2">Margin</th>
                <th className="py-2">Conv %</th>
                <th className="py-2">Return %</th>
                <th className="py-2">Stock</th>
              </tr>
            </thead>
            <tbody>
              {filtered.slice(0, 25).map((p) => (
                <tr key={p.product_id} className="border-b border-slate-100">
                  <td className="py-2 font-mono text-[11px] text-slate-500">{p.sku}</td>
                  <td className="py-2 font-medium text-slate-900">{p.name}</td>
                  <td className="py-2 text-slate-600">{p.category}</td>
                  <td className="py-2 tabular-nums">{p.units_sold}</td>
                  <td className="py-2 font-semibold tabular-nums">${p.revenue.toLocaleString()}</td>
                  <td className="py-2 tabular-nums">{p.margin_pct}%</td>
                  <td className="py-2 tabular-nums">{p.conversion_rate_pct}%</td>
                  <td className="py-2 tabular-nums">{p.return_rate_pct}%</td>
                  <td className="py-2 tabular-nums">{p.stock_on_hand}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

