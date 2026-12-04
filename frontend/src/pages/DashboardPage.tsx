import React, { useCallback, useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Lightbulb } from "lucide-react";
import { apiRequest } from "../api/client";
import { ErrorState, KpiCard, LoadingState } from "../components/DataState";
import type { AutomatedInsight, DashboardResponse } from "../types";

interface ComparisonResponse {
  window_days: number;
  deltas_pct: { revenue: number; orders: number; average_order_value: number };
}

export const DashboardPage: React.FC = () => {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [comparison, setComparison] = useState<ComparisonResponse | null>(null);
  const [insights, setInsights] = useState<AutomatedInsight[]>([]);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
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
      const qs = params.toString() ? `?${params.toString()}` : "";

      const [dash, comp, ins] = await Promise.all([
        apiRequest<DashboardResponse>(`/analytics/dashboard${qs}`),
        apiRequest<ComparisonResponse>(`/analytics/comparison?days=${compareDays}`),
        apiRequest<AutomatedInsight[]>("/intelligence/insights"),
      ]);
      setData(dash);
      setComparison(comp);
      setInsights(ins);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate, compareDays]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  if (loading) return <LoadingState />;
  if (error) return <ErrorState message={error} onRetry={loadData} />;
  if (!data) return null;

  const { kpis } = data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Executive Business Overview</h1>
          <p className="mt-1 text-sm text-slate-500">
            Revenue velocity, channel performance, customer acquisition, and automated intelligence.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
            aria-label="Start date"
          />
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
            aria-label="End date"
          />
          <select
            value={compareDays}
            onChange={(e) => setCompareDays(Number(e.target.value))}
            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
          >
            <option value={30}>Compare 30d vs prior 30d</option>
            <option value={60}>Compare 60d vs prior 60d</option>
            <option value={90}>Compare 90d vs prior 90d</option>
          </select>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <KpiCard
          label="Total Revenue"
          value={`$${kpis.total_revenue.toLocaleString()}`}
          delta={comparison?.deltas_pct.revenue}
          sublabel={`Margin ${kpis.gross_margin_pct.toFixed(1)}%`}
        />
        <KpiCard
          label="Total Orders"
          value={kpis.total_orders.toLocaleString()}
          delta={comparison?.deltas_pct.orders}
          sublabel="Completed transactions"
        />
        <KpiCard
          label="Avg Order Value"
          value={`$${kpis.average_order_value.toFixed(2)}`}
          delta={comparison?.deltas_pct.average_order_value}
          sublabel="Basket average"
        />
        <KpiCard
          label="Total Customers"
          value={kpis.total_customers.toLocaleString()}
          sublabel="Tracked buyer profiles"
        />
        <KpiCard
          label="Active Products"
          value={kpis.total_products.toLocaleString()}
          sublabel={`Growth ${kpis.revenue_growth_pct >= 0 ? "+" : ""}${kpis.revenue_growth_pct}%`}
        />
      </div>

      {/* Revenue Trajectory + Channel Performance */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 lg:col-span-2">
          <h2 className="text-sm font-semibold text-slate-900">Monthly Revenue &amp; Order Trajectory</h2>
          <div className="mt-4 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.monthly_sales}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="revenue"
                  stroke="#2563eb"
                  fill="#dbeafe"
                  strokeWidth={2}
                  name="Revenue ($)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Sales by Channel</h2>
          <div className="mt-4 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.channel_breakdown} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="channel" width={90} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="revenue" fill="#0f172a" radius={[0, 4, 4, 0]} name="Revenue ($)" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Automated Executive Insights + Acquisition */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 lg:col-span-2">
          <div className="flex items-center gap-2">
            <Lightbulb className="h-4 w-4 text-amber-500" />
            <h2 className="text-sm font-semibold text-slate-900">Automated Business Insights</h2>
          </div>
          <div className="mt-4 space-y-3">
            {insights.map((item, idx) => (
              <div key={idx} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-blue-700 uppercase">{item.category}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${
                      item.severity === "critical"
                        ? "bg-red-100 text-red-700"
                        : item.severity === "warning"
                          ? "bg-amber-100 text-amber-800"
                          : "bg-emerald-100 text-emerald-700"
                    }`}
                  >
                    {item.severity}
                  </span>
                </div>
                <p className="mt-1 text-sm font-semibold text-slate-900">{item.title}</p>
                <p className="mt-1 text-xs text-slate-600">{item.summary}</p>
                <p className="mt-1.5 text-xs font-medium text-slate-800">Action: {item.recommended_action}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Customer Acquisition Channels</h2>
          <div className="mt-4 space-y-3">
            {data.customer_acquisition.map((row) => (
              <div key={row.channel} className="flex items-center justify-between border-b border-slate-100 pb-2 text-sm">
                <span className="capitalize text-slate-700">{row.channel.replace("_", " ")}</span>
                <span className="font-semibold text-slate-900 tabular-nums">{row.customers}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

