import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";
import { MetricStrip, PageHeader, Panel, StatusBadge } from "../components/UiPrimitives";
import type { AutomatedInsight, DashboardResponse } from "../types";

export const DashboardPage: React.FC = () => {
  const [data, setData] = useState<(DashboardResponse & { recent_activities?: any[] }) | null>(null);
  const [comparison, setComparison] = useState<any>(null);
  const [custData, setCustData] = useState<any>(null);
  const [prodData, setProdData] = useState<any>(null);
  const [invData, setInvData] = useState<any>(null);
  const [trendsData, setTrendsData] = useState<any>(null);
  const [geoData, setGeoData] = useState<any>(null);
  const [channelData, setChannelData] = useState<any>(null);
  const [insights, setInsights] = useState<AutomatedInsight[]>([]);
  const [categories, setCategories] = useState<string[]>([]);

  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [segmentFilter, setSegmentFilter] = useState("");
  const [compareDays, setCompareDays] = useState(30);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams();
      if (startDate) params.set("start_date", `${startDate}T00:00:00Z`);
      if (endDate) params.set("end_date", `${endDate}T23:59:59Z`);
      if (categoryFilter) params.set("category", categoryFilter);
      if (segmentFilter) params.set("segment", segmentFilter);
      const qs = params.toString() ? `?${params.toString()}` : "";

      const [dash, comp, cust, prod, inv, tr, geo, chan, ins, cats] = await Promise.all([
        apiRequest<any>(`/analytics/dashboard${qs}`),
        apiRequest<any>(`/analytics/comparison?days=${compareDays}`),
        apiRequest<any>("/analytics/customers"),
        apiRequest<any>("/analytics/products"),
        apiRequest<any>("/analytics/inventory"),
        apiRequest<any>("/intelligence/trends"),
        apiRequest<any>("/analytics/geography"),
        apiRequest<any>("/analytics/channels"),
        apiRequest<AutomatedInsight[]>("/intelligence/insights"),
        apiRequest<Array<{ name: string }>>("/catalog/categories"),
      ]);
      setData(dash);
      setComparison(comp);
      setCustData(cust);
      setProdData(prod);
      setInvData(inv);
      setTrendsData(tr);
      setGeoData(geo);
      setChannelData(chan);
      setInsights(ins);
      setCategories(cats.map((c) => c.name));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load executive overview");
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate, categoryFilter, segmentFilter, compareDays]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  if (loading) return <LoadingState label="Aggregating commerce telemetry..." />;
  if (error) return <ErrorState message={error} onRetry={loadData} />;
  if (!data) return null;

  const { kpis } = data;
  const periodCompareChart = comparison
    ? [
        {
          metric: "Revenue ($)",
          Current: comparison.current_period.total_revenue,
          Prior: comparison.previous_period.total_revenue,
        },
      ]
    : [];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Business Performance Overview"
        subtitle="Real-time commercial telemetry across orders, customer segments, catalog velocity, and inventory health."
        actions={
          <>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="rounded border border-slate-300 bg-white px-2 py-1 text-xs"
              aria-label="Filter start date"
            />
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="rounded border border-slate-300 bg-white px-2 py-1 text-xs"
              aria-label="Filter end date"
            />
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="rounded border border-slate-300 bg-white px-2 py-1 text-xs"
              aria-label="Filter category"
            >
              <option value="">All Categories</option>
              {categories.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
            <select
              value={segmentFilter}
              onChange={(e) => setSegmentFilter(e.target.value)}
              className="rounded border border-slate-300 bg-white px-2 py-1 text-xs"
              aria-label="Filter segment"
            >
              <option value="">All Segments</option>
              {(custData?.segments || []).map((s: any) => (
                <option key={s.segment} value={s.segment}>
                  {s.segment}
                </option>
              ))}
            </select>
            <select
              value={compareDays}
              onChange={(e) => setCompareDays(Number(e.target.value))}
              className="rounded border border-slate-300 bg-white px-2 py-1 text-xs"
              aria-label="Comparison window"
            >
              <option value={30}>30d vs prior</option>
              <option value={60}>60d vs prior</option>
              <option value={90}>90d vs prior</option>
            </select>
          </>
        }
      />

      {/* Single unified 4-KPI bar */}
      <MetricStrip
        items={[
          {
            label: "Net Revenue",
            value: `$${kpis.total_revenue.toLocaleString()}`,
            delta: comparison?.deltas_pct?.revenue ?? null,
            sublabel: `Gross margin ${kpis.gross_margin_pct.toFixed(1)}%`,
          },
          {
            label: "Completed Orders",
            value: kpis.total_orders.toLocaleString(),
            delta: comparison?.deltas_pct?.orders ?? null,
            sublabel: `${kpis.total_customers.toLocaleString()} total customers`,
          },
          {
            label: "Average Order Value",
            value: `$${kpis.average_order_value.toFixed(2)}`,
            delta: comparison?.deltas_pct?.average_order_value ?? null,
            sublabel: `${kpis.total_products} active SKUs`,
          },
          {
            label: "Inventory & Risk",
            value: `${invData?.summary?.low_stock_count ?? 0} Low Stock`,
            sublabel: `${invData?.summary?.overstock_count ?? 0} overstock · ${invData?.summary?.avg_turnover_ratio ?? 0}x turnover`,
          },
        ]}
      />

      {/* Row 1: Revenue + Orders Dual Trajectory & Period Comparison */}
      <div className="grid gap-4 lg:grid-cols-12">
        <Panel
          title="Revenue & Order Volume Trajectory"
          subtitle="Monthly revenue ($) overlaid with order count"
          className="lg:col-span-8"
        >
          <div className="h-68">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={data.monthly_sales}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 11, fill: "#64748b" }} />
                <YAxis yAxisId="left" tick={{ fontSize: 11, fill: "#64748b" }} />
                <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11, fill: "#64748b" }} />
                <Tooltip />
                <Area
                  yAxisId="left"
                  type="monotone"
                  dataKey="revenue"
                  stroke="#1d4ed8"
                  fill="#eff6ff"
                  strokeWidth={2}
                  name="Revenue ($)"
                />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="orders"
                  stroke="#0f766e"
                  strokeWidth={2}
                  dot={false}
                  name="Orders"
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel
          title={`Sales Comparison (${compareDays}d Window)`}
          subtitle="Current window vs immediately preceding period"
          className="lg:col-span-4"
        >
          <div className="h-44">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={periodCompareChart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="metric" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="Prior" fill="#94a3b8" radius={[3, 3, 0, 0]} />
                <Bar dataKey="Current" fill="#1d4ed8" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 space-y-1.5 border-t border-slate-200 pt-2.5 text-xs">
            <p className="font-medium text-slate-700">Customer Acquisition by Channel</p>
            {data.customer_acquisition.slice(0, 4).map((c) => (
              <div key={c.channel} className="flex justify-between text-slate-600">
                <span className="capitalize">{c.channel.replace("_", " ")}</span>
                <span className="font-semibold text-slate-900 tabular-nums">{c.customers}</span>
              </div>
            ))}
          </div>
        </Panel>
      </div>

      {/* Row 2: Product Performance Rankings & Customer Segmentation */}
      <div className="grid gap-4 lg:grid-cols-12">
        <Panel
          title="Top Performing Products"
          subtitle="Ranked by realized net revenue"
          className="lg:col-span-7"
          noPadding
          actions={
            <Link to="/app/products" className="text-xs font-medium text-blue-600 hover:underline">
              Full Catalog →
            </Link>
          }
        >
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
                </tr>
              </thead>
              <tbody>
                {(prodData?.best_selling || []).slice(0, 7).map((p: any) => (
                  <tr key={p.product_id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="px-4 py-2 font-mono text-[11px] text-slate-500">{p.sku}</td>
                    <td className="px-4 py-2 font-medium text-slate-900">{p.name}</td>
                    <td className="px-4 py-2 text-slate-600">{p.category}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{p.units_sold}</td>
                    <td className="px-4 py-2 text-right font-semibold tabular-nums">
                      ${p.revenue.toLocaleString()}
                    </td>
                    <td className="px-4 py-2 text-right tabular-nums">{p.margin_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>

        <Panel
          title="Customer Segmentation & Trend Signals"
          subtitle="RFM value distribution + top surging SKUs"
          className="lg:col-span-5"
        >
          <div className="h-44">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={custData?.segments || []} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 10 }} />
                <YAxis type="category" dataKey="segment" width={110} tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="total_revenue" fill="#0f766e" radius={[0, 3, 3, 0]} name="Revenue ($)" />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 border-t border-slate-200 pt-2.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-700">Emerging Trend Indicators</span>
              <Link to="/app/trends" className="text-[11px] text-blue-600 hover:underline">
                View Trends
              </Link>
            </div>
            <div className="mt-2 space-y-1.5">
              {(trendsData?.emerging_products || []).slice(0, 3).map((t: any) => (
                <div key={t.product_id} className="flex items-center justify-between text-xs">
                  <span className="truncate text-slate-700">{t.name}</span>
                  <StatusBadge tone={t.trend_status === "Surging" ? "success" : "neutral"}>
                    {t.demand_growth_pct >= 0 ? "+" : ""}
                    {t.demand_growth_pct}% (45d)
                  </StatusBadge>
                </div>
              ))}
            </div>
          </div>
        </Panel>
      </div>

      {/* Row 3: Important Business Alerts & Recent Business Activities */}
      <div className="grid gap-4 lg:grid-cols-12">
        <Panel
          title="Priority Business Insights & Alerts"
          className="lg:col-span-7"
          actions={
            <Link to="/app/insights" className="text-xs font-medium text-blue-600 hover:underline">
              Open Insights Hub →
            </Link>
          }
        >
          <div className="space-y-2.5">
            {insights.slice(0, 4).map((ins, i) => (
              <div key={i} className="flex items-start justify-between gap-3 rounded border border-slate-200 bg-slate-50/60 p-3">
                <div>
                  <div className="flex items-center gap-2">
                    <StatusBadge
                      tone={
                        ins.severity === "critical"
                          ? "danger"
                          : ins.severity === "warning"
                            ? "warning"
                            : ins.severity === "positive"
                              ? "success"
                              : "info"
                      }
                    >
                      {ins.category}
                    </StatusBadge>
                    <span className="text-xs font-semibold text-slate-900">{ins.title}</span>
                  </div>
                  <p className="mt-1 text-xs text-slate-600">{ins.summary}</p>
                </div>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Recent Order Activity" className="lg:col-span-5" noPadding>
          <div className="divide-y divide-slate-100">
            {(data.recent_activities || []).slice(0, 6).map((act) => (
              <div key={act.reference} className="flex items-center justify-between px-4 py-2.5 text-xs">
                <div className="min-w-0">
                  <p className="truncate font-medium text-slate-900">{act.actor}</p>
                  <p className="font-mono text-[11px] text-slate-500">
                    {act.reference} · {act.channel}
                  </p>
                </div>
                <div className="text-right">
                  <p className="font-semibold text-slate-900 tabular-nums">${act.amount.toFixed(2)}</p>
                  <span className="text-[10px] text-emerald-700 uppercase">{act.status}</span>
                </div>
              </div>
            ))}
          </div>
        </Panel>
      </div>

      {/* Row 4: Channel Attribution & Regional Revenue Mix */}
      <div className="grid gap-4 lg:grid-cols-12">
        <Panel
          title="Channel Attribution & Margin Mix"
          subtitle={`Top margin channel: ${channelData?.summary?.highest_margin_channel ?? "N/A"}`}
          className="lg:col-span-6"
          noPadding
        >
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Channel</th>
                  <th className="px-4 py-2 text-right">Orders</th>
                  <th className="px-4 py-2 text-right">Revenue</th>
                  <th className="px-4 py-2 text-right">Margin %</th>
                  <th className="px-4 py-2 text-right">Promo Share</th>
                </tr>
              </thead>
              <tbody>
                {(channelData?.channels || []).map((c: any) => (
                  <tr key={c.channel} className="border-b border-slate-100">
                    <td className="px-4 py-2 font-medium text-slate-900 capitalize">{c.channel}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{c.orders}</td>
                    <td className="px-4 py-2 text-right font-semibold tabular-nums">${c.revenue.toLocaleString()}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{c.gross_margin_pct}%</td>
                    <td className="px-4 py-2 text-right tabular-nums">{c.promo_order_share_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>

        <Panel
          title="Regional Revenue & Repeat Buyer Concentration"
          subtitle={`${geoData?.summary?.total_countries ?? 0} countries · ${geoData?.summary?.total_cities ?? 0} cities tracked`}
          className="lg:col-span-6"
          noPadding
        >
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Country</th>
                  <th className="px-4 py-2 text-right">Buyers</th>
                  <th className="px-4 py-2 text-right">Revenue</th>
                  <th className="px-4 py-2 text-right">Share</th>
                  <th className="px-4 py-2 text-right">Repeat %</th>
                </tr>
              </thead>
              <tbody>
                {(geoData?.countries || []).slice(0, 6).map((g: any) => (
                  <tr key={g.country} className="border-b border-slate-100">
                    <td className="px-4 py-2 font-medium text-slate-900">{g.country}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{g.active_buyers}</td>
                    <td className="px-4 py-2 text-right font-semibold tabular-nums">${g.revenue.toLocaleString()}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{g.revenue_share_pct}%</td>
                    <td className="px-4 py-2 text-right tabular-nums">{g.repeat_buyer_rate_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      </div>
    </div>
  );
};
