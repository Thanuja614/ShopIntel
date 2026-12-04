import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";
import { PageHeader, Panel, StatusBadge } from "../components/UiPrimitives";

export const TrendsPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/intelligence/trends")
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load trend predictions"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState label="Computing seasonal indices and emerging demand slopes..." />;
  if (error) return <ErrorState message={error} />;
  if (!data) return null;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Shopping Trend Prediction"
        subtitle="12-month seasonal demand index, festival peak windows, category momentum, and emerging SKU demand slopes."
      />

      <div className="grid gap-4 lg:grid-cols-12">
        <Panel title="12-Month Seasonal Demand Index" className="lg:col-span-8">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.seasonal_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="seasonal_index" fill="#1d4ed8" radius={[3, 3, 0, 0]} name="Seasonal Index" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel title="Predicted Peak Windows & Category Momentum" className="lg:col-span-4">
          <div className="space-y-2.5">
            {data.peak_windows?.map((w: any) => (
              <div key={w.month} className="rounded border border-slate-200 bg-slate-50 p-2.5 text-xs">
                <div className="flex justify-between font-semibold text-slate-900">
                  <span>{w.month}</span>
                  <span className="tabular-nums">{w.seasonal_index}x</span>
                </div>
                <p className="mt-0.5 text-[11px] text-slate-600">
                  {w.season_label} · ${w.historical_revenue.toLocaleString()}
                </p>
              </div>
            ))}
          </div>
          <div className="mt-4 border-t border-slate-200 pt-3">
            <p className="text-xs font-semibold text-slate-800">Category 45d Momentum</p>
            <div className="mt-2 space-y-1.5 text-xs">
              {(data.category_predictions || []).slice(0, 5).map((c: any) => (
                <div key={c.category} className="flex justify-between">
                  <span className="text-slate-600">{c.category}</span>
                  <span className="font-semibold tabular-nums">
                    {c.momentum_pct >= 0 ? "+" : ""}
                    {c.momentum_pct}%
                  </span>
                </div>
              ))}
            </div>
          </div>
        </Panel>
      </div>

      <Panel title="Emerging Product Demand Predictions" noPadding>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                <th className="px-4 py-2">SKU</th>
                <th className="px-4 py-2">Product</th>
                <th className="px-4 py-2">Category</th>
                <th className="px-4 py-2 text-right">45d Units</th>
                <th className="px-4 py-2 text-right">Growth %</th>
                <th className="px-4 py-2 text-right">Weekly Slope</th>
                <th className="px-4 py-2 text-right">Proj. 30d</th>
                <th className="px-4 py-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {data.emerging_products?.map((p: any) => (
                <tr key={p.product_id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="px-4 py-2 font-mono text-[11px] text-slate-500">{p.sku}</td>
                  <td className="px-4 py-2 font-medium text-slate-900">{p.name}</td>
                  <td className="px-4 py-2 text-slate-600">{p.category}</td>
                  <td className="px-4 py-2 text-right tabular-nums">{p.recent_45d_units}</td>
                  <td className="px-4 py-2 text-right tabular-nums">{p.demand_growth_pct}%</td>
                  <td className="px-4 py-2 text-right font-mono tabular-nums">{p.weekly_velocity_slope}</td>
                  <td className="px-4 py-2 text-right font-semibold tabular-nums">{p.predicted_next_30d_units}</td>
                  <td className="px-4 py-2">
                    <StatusBadge
                      tone={p.trend_status === "Surging" ? "success" : p.trend_status === "Declining" ? "danger" : "neutral"}
                    >
                      {p.trend_status}
                    </StatusBadge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  );
};

export const RecommendationsPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [products, setProducts] = useState<any[]>([]);
  const [selectedProduct, setSelectedProduct] = useState<string>("");
  const [loading, setLoading] = useState(true);

  const load = async (pid?: string) => {
    setLoading(true);
    const qs = pid ? `?product_id=${pid}&limit=6` : "?limit=6";
    const [recs, catalog] = await Promise.all([
      apiRequest(`/intelligence/recommendations${qs}`),
      apiRequest<{ items: any[] }>("/catalog/products?page_size=50"),
    ]);
    setData(recs);
    setProducts(catalog.items);
    setLoading(false);
  };

  useEffect(() => {
    void load();
  }, []);

  if (loading || !data) return <LoadingState label="Running collaborative filtering & Apriori association mining..." />;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Recommendation & Association Mining Engine"
        subtitle="Item-based cosine similarity, trend-weighted suggestions, and co-purchase lift rules."
        actions={
          <select
            value={selectedProduct}
            onChange={(e) => {
              setSelectedProduct(e.target.value);
              void load(e.target.value);
            }}
            className="rounded border border-slate-300 bg-white px-2.5 py-1 text-xs"
          >
            <option value="">Anchor SKU (Auto Top Product)</option>
            {products.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        }
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Similar & Cross-Sell Recommendations" noPadding>
          <div className="divide-y divide-slate-100">
            {data.similar_products?.map((item: any) => (
              <div key={item.product_id} className="flex items-center justify-between px-4 py-2.5 text-xs">
                <div>
                  <p className="font-medium text-slate-900">{item.name}</p>
                  <p className="text-[11px] text-slate-500">{item.reason}</p>
                </div>
                <span className="font-semibold text-slate-900 tabular-nums">${item.unit_price}</span>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Trend-Weighted Popularity Recommendations" noPadding>
          <div className="divide-y divide-slate-100">
            {data.trending_recommendations?.map((item: any) => (
              <div key={item.product_id} className="flex items-center justify-between px-4 py-2.5 text-xs">
                <div>
                  <p className="font-medium text-slate-900">{item.name}</p>
                  <p className="text-[11px] text-slate-500">{item.reason}</p>
                </div>
                <StatusBadge tone="success">Score {item.score}</StatusBadge>
              </div>
            ))}
          </div>
        </Panel>
      </div>

      <Panel title="Frequently Bought Together (Association Rule Mining)" noPadding>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                <th className="px-4 py-2">Antecedent Product</th>
                <th className="px-4 py-2">Consequent Bundle</th>
                <th className="px-4 py-2 text-right">Co-Occurrences</th>
                <th className="px-4 py-2 text-right">Support</th>
                <th className="px-4 py-2 text-right">Confidence</th>
                <th className="px-4 py-2 text-right">Lift</th>
              </tr>
            </thead>
            <tbody>
              {data.frequently_bought_together?.map((r: any, i: number) => (
                <tr key={i} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="px-4 py-2 font-medium text-slate-900">{r.antecedent_name}</td>
                  <td className="px-4 py-2 font-medium text-blue-700">{r.consequent_name}</td>
                  <td className="px-4 py-2 text-right tabular-nums">{r.co_occurrences}</td>
                  <td className="px-4 py-2 text-right tabular-nums">{(r.support * 100).toFixed(2)}%</td>
                  <td className="px-4 py-2 text-right tabular-nums">{(r.confidence * 100).toFixed(1)}%</td>
                  <td className="px-4 py-2 text-right font-semibold tabular-nums">{r.lift}x</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  );
};
