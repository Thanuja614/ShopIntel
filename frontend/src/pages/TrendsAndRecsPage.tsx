import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";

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

  if (loading) return <LoadingState label="Computing seasonal indices and emerging product velocity..." />;
  if (error) return <ErrorState message={error} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Shopping Trend Prediction</h1>
        <p className="mt-1 text-sm text-slate-500">
          Seasonal demand indices, festival peak windows, category momentum, and emerging SKU velocity.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 lg:col-span-2">
          <h2 className="text-sm font-semibold text-slate-900">12-Month Seasonal Demand Index</h2>
          <div className="mt-4 h-68">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.seasonal_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="seasonal_index" fill="#2563eb" radius={[4, 4, 0, 0]} name="Seasonal Index" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Predicted Peak Windows</h2>
          <div className="mt-4 space-y-3">
            {data.peak_windows?.map((w: any) => (
              <div key={w.month} className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                <div className="flex justify-between font-semibold text-slate-900">
                  <span>{w.month}</span>
                  <span>Index {w.seasonal_index}x</span>
                </div>
                <p className="mt-1 text-slate-600">
                  {w.season_label} · ${w.historical_revenue.toLocaleString()} revenue
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="text-sm font-semibold text-slate-900">Emerging Product Demand Predictions</h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2">Product</th>
                <th className="py-2">Category</th>
                <th className="py-2">Recent 45d Units</th>
                <th className="py-2">Growth %</th>
                <th className="py-2">Projected 30d</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {data.emerging_products?.map((p: any) => (
                <tr key={p.product_id} className="border-b border-slate-100">
                  <td className="py-2.5 font-medium text-slate-900">{p.name}</td>
                  <td className="py-2.5 text-slate-600">{p.category}</td>
                  <td className="py-2.5 tabular-nums">{p.recent_45d_units}</td>
                  <td className="py-2.5 tabular-nums">{p.demand_growth_pct}%</td>
                  <td className="py-2.5 font-semibold tabular-nums">{p.predicted_next_30d_units} units</td>
                  <td className="py-2.5">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        p.trend_status === "Surging"
                          ? "bg-emerald-100 text-emerald-700"
                          : p.trend_status === "Declining"
                            ? "bg-rose-100 text-rose-700"
                            : "bg-slate-100 text-slate-700"
                      }`}
                    >
                      {p.trend_status}
                    </span>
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

  if (loading || !data) return <LoadingState label="Computing collaborative filtering & association rules..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Recommendation &amp; Association Mining Engine
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Item-based cosine similarity, trend-weighted suggestions, and Apriori co-purchase rules.
          </p>
        </div>
        <select
          value={selectedProduct}
          onChange={(e) => {
            setSelectedProduct(e.target.value);
            void load(e.target.value);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
        >
          <option value="">Anchor Product (Auto Top SKU)</option>
          {products.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Similar &amp; Cross-Sell Products</h2>
          <div className="mt-3 space-y-2.5">
            {data.similar_products?.map((item: any) => (
              <div key={item.product_id} className="flex items-center justify-between rounded-lg border border-slate-200 p-3 text-xs">
                <div>
                  <p className="font-semibold text-slate-900">{item.name}</p>
                  <p className="text-slate-500">{item.reason}</p>
                </div>
                <span className="font-semibold text-blue-700 tabular-nums">${item.unit_price}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Trending Product Recommendations</h2>
          <div className="mt-3 space-y-2.5">
            {data.trending_recommendations?.map((item: any) => (
              <div key={item.product_id} className="flex items-center justify-between rounded-lg border border-slate-200 p-3 text-xs">
                <div>
                  <p className="font-semibold text-slate-900">{item.name}</p>
                  <p className="text-slate-500">{item.reason}</p>
                </div>
                <span className="rounded bg-emerald-50 px-2 py-0.5 font-semibold text-emerald-700 tabular-nums">
                  Score {item.score}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="text-sm font-semibold text-slate-900">Frequently Bought Together (Association Rules)</h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2">If Customer Buys</th>
                <th className="py-2">Recommend Bundle</th>
                <th className="py-2">Co-Occurrences</th>
                <th className="py-2">Confidence</th>
                <th className="py-2">Lift</th>
              </tr>
            </thead>
            <tbody>
              {data.frequently_bought_together?.map((r: any, i: number) => (
                <tr key={i} className="border-b border-slate-100">
                  <td className="py-2.5 font-medium text-slate-900">{r.antecedent_name}</td>
                  <td className="py-2.5 font-medium text-blue-700">{r.consequent_name}</td>
                  <td className="py-2.5 tabular-nums">{r.co_occurrences}</td>
                  <td className="py-2.5 tabular-nums">{(r.confidence * 100).toFixed(1)}%</td>
                  <td className="py-2.5 font-semibold tabular-nums">{r.lift}x</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

