import React, { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, KpiCard, LoadingState } from "../components/DataState";

export const InventoryPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [restockMsg, setRestockMsg] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest("/analytics/inventory");
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load inventory analytics");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const restockProduct = async (productId: number, qty: number) => {
    await apiRequest("/catalog/inventory/adjust", {
      method: "POST",
      body: JSON.stringify({ product_id: productId, change_qty: Math.max(qty, 25), reason: "restock_po" }),
    });
    setRestockMsg(`Restocked product #${productId} by +${Math.max(qty, 25)} units.`);
    void load();
  };

  if (loading) return <LoadingState label="Evaluating stock velocity and days-of-supply..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Intelligent Inventory Planning</h1>
        <p className="mt-1 text-sm text-slate-500">
          Stockout risk alerts, overstock detection, turnover ratios, and demand-based restock quantities.
        </p>
      </div>

      {restockMsg && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-800">
          {restockMsg}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard label="Tracked SKUs" value={String(data.summary.total_skus)} />
        <KpiCard label="Inventory Cost Value" value={`$${data.summary.total_inventory_cost_value.toLocaleString()}`} />
        <KpiCard label="Low-Stock Alerts" value={String(data.summary.low_stock_count)} />
        <KpiCard label="Overstock SKUs" value={String(data.summary.overstock_count)} sublabel={`Avg Turnover ${data.summary.avg_turnover_ratio}x`} />
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="text-sm font-semibold text-slate-900">Stock Availability &amp; Restock Recommendations</h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2">SKU</th>
                <th className="py-2">Product</th>
                <th className="py-2">On Hand</th>
                <th className="py-2">30d Sold</th>
                <th className="py-2">Days Supply</th>
                <th className="py-2">Turnover</th>
                <th className="py-2">Status</th>
                <th className="py-2">Suggested Restock</th>
                <th className="py-2">Action</th>
              </tr>
            </thead>
            <tbody>
              {data.items.slice(0, 25).map((item: any) => (
                <tr key={item.product_id} className="border-b border-slate-100">
                  <td className="py-2 font-mono text-[11px] text-slate-500">{item.sku}</td>
                  <td className="py-2 font-medium text-slate-900">{item.name}</td>
                  <td className="py-2 tabular-nums">{item.quantity_on_hand}</td>
                  <td className="py-2 tabular-nums">{item.sold_last_30d}</td>
                  <td className="py-2 tabular-nums">{item.days_of_supply}d</td>
                  <td className="py-2 tabular-nums">{item.turnover_ratio}x</td>
                  <td className="py-2">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        item.status === "low_stock"
                          ? "bg-red-100 text-red-700"
                          : item.status === "overstock"
                            ? "bg-amber-100 text-amber-800"
                            : "bg-emerald-100 text-emerald-700"
                      }`}
                    >
                      {item.status.replace("_", " ")}
                    </span>
                  </td>
                  <td className="py-2 font-semibold tabular-nums">{item.suggested_restock_qty}</td>
                  <td className="py-2">
                    {item.suggested_restock_qty > 0 && (
                      <button
                        onClick={() => void restockProduct(item.product_id, item.suggested_restock_qty)}
                        className="rounded bg-blue-600 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-blue-700"
                      >
                        Restock
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export const MarketingPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiRequest("/analytics/marketing")
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  if (loading || !data) return <LoadingState label="Computing campaign ROI, ROAS, and CAC..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Marketing Campaign &amp; ROI Analytics</h1>
        <p className="mt-1 text-sm text-slate-500">
          Campaign attribution, customer acquisition cost, promotional effectiveness, and discount impact.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard label="Total Ad Spend" value={`$${data.summary.total_spend.toLocaleString()}`} />
        <KpiCard label="Attributed Revenue" value={`$${data.summary.total_attributed_revenue.toLocaleString()}`} />
        <KpiCard label="Blended ROI" value={`${data.summary.overall_roi_pct}%`} />
        <KpiCard label="Blended CAC" value={`$${data.summary.blended_cac}`} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Campaign Spend vs Attributed Revenue</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.campaigns}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="spend" fill="#94a3b8" name="Spend ($)" />
                <Bar dataKey="attributed_revenue" fill="#2563eb" name="Revenue ($)" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Discount Impact Analysis</h2>
          <div className="mt-4 grid grid-cols-2 gap-4 text-xs">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
              <span className="text-slate-500">Discounted Orders</span>
              <p className="mt-1 text-xl font-bold text-slate-900 tabular-nums">
                {data.discount_impact.discounted_orders}
              </p>
              <p className="mt-1 text-slate-600">AOV: ${data.discount_impact.discounted_aov}</p>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
              <span className="text-slate-500">Full-Price Orders</span>
              <p className="mt-1 text-xl font-bold text-slate-900 tabular-nums">
                {data.discount_impact.full_price_orders}
              </p>
              <p className="mt-1 text-slate-600">AOV: ${data.discount_impact.full_price_aov}</p>
            </div>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="text-sm font-semibold text-slate-900">Campaign Performance Breakdown</h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2">Campaign</th>
                <th className="py-2">Channel</th>
                <th className="py-2">Spend</th>
                <th className="py-2">Revenue</th>
                <th className="py-2">ROAS</th>
                <th className="py-2">ROI %</th>
                <th className="py-2">CAC</th>
                <th className="py-2">CTR %</th>
              </tr>
            </thead>
            <tbody>
              {data.campaigns.map((c: any) => (
                <tr key={c.id} className="border-b border-slate-100">
                  <td className="py-2.5 font-medium text-slate-900">{c.name}</td>
                  <td className="py-2.5 capitalize text-slate-600">{c.channel.replace("_", " ")}</td>
                  <td className="py-2.5 tabular-nums">${c.spend.toLocaleString()}</td>
                  <td className="py-2.5 font-semibold tabular-nums">${c.attributed_revenue.toLocaleString()}</td>
                  <td className="py-2.5 tabular-nums">{c.roas}x</td>
                  <td className="py-2.5 text-emerald-700 tabular-nums">{c.roi_pct}%</td>
                  <td className="py-2.5 tabular-nums">${c.cac}</td>
                  <td className="py-2.5 tabular-nums">{c.ctr_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

