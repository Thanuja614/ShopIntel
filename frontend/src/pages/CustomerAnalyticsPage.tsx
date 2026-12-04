import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, KpiCard, LoadingState } from "../components/DataState";

interface CustomerAnalyticsData {
  summary: {
    total_customers: number;
    repeat_customers: number;
    repeat_purchase_rate_pct: number;
    avg_clv: number;
    avg_frequency: number;
  };
  segments: Array<{ segment: string; customers: number; total_revenue: number; avg_clv: number }>;
  clusters: Array<{ cluster: string; customers: number; avg_recency_days: number; avg_frequency: number; avg_spend: number }>;
  retention_cohorts: Array<{ cohort: string; customers: number }>;
}

interface ChurnData {
  model_metrics: {
    algorithm: string;
    accuracy: number;
    roc_auc: number;
    high_risk_count: number;
    medium_risk_count: number;
    low_risk_count: number;
  };
  predictions: Array<{
    customer_id: number;
    external_id: string;
    full_name: string;
    segment: string;
    frequency: number;
    total_spend: number;
    recency_days: number;
    churn_probability: number;
    risk_tier: string;
  }>;
}

export const CustomerAnalyticsPage: React.FC = () => {
  const [custData, setCustData] = useState<CustomerAnalyticsData | null>(null);
  const [churnData, setChurnData] = useState<ChurnData | null>(null);
  const [riskFilter, setRiskFilter] = useState("ALL");
  const [historyModal, setHistoryModal] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = async () => {
      try {
        const [c, ch] = await Promise.all([
          apiRequest<CustomerAnalyticsData>("/analytics/customers"),
          apiRequest<ChurnData>("/intelligence/churn"),
        ]);
        setCustData(c);
        setChurnData(ch);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load customer intelligence");
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, []);

  const openHistory = async (customerId: number) => {
    const res = await apiRequest(`/analytics/customers/${customerId}/history`);
    setHistoryModal(res);
  };

  if (loading) return <LoadingState label="Running RFM segmentation, K-Means clustering, and churn ML..." />;
  if (error) return <ErrorState message={error} />;
  if (!custData || !churnData) return null;

  const filteredChurn = churnData.predictions.filter(
    (p) => riskFilter === "ALL" || p.risk_tier === riskFilter,
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Customer Behavior &amp; Churn Intelligence</h1>
        <p className="mt-1 text-sm text-slate-500">
          RFM segmentation, K-Means clustering, retention cohorts, CLV, and Random Forest churn risk scoring.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard label="Total Customers" value={custData.summary.total_customers.toLocaleString()} />
        <KpiCard
          label="Repeat Purchase Rate"
          value={`${custData.summary.repeat_purchase_rate_pct}%`}
          sublabel={`${custData.summary.repeat_customers} repeat buyers`}
        />
        <KpiCard label="Average Projected CLV" value={`$${custData.summary.avg_clv.toLocaleString()}`} />
        <KpiCard
          label="High Churn Risk"
          value={String(churnData.model_metrics.high_risk_count)}
          sublabel={`Model ROC-AUC ${churnData.model_metrics.roc_auc}`}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">RFM Segment Revenue Distribution</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={custData.segments}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="segment" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="total_revenue" fill="#2563eb" radius={[4, 4, 0, 0]} name="Revenue ($)" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">K-Means Smart Behavioral Clusters</h2>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500">
                  <th className="py-2">Cluster</th>
                  <th className="py-2">Customers</th>
                  <th className="py-2">Avg Recency</th>
                  <th className="py-2">Avg Orders</th>
                  <th className="py-2">Avg Spend</th>
                </tr>
              </thead>
              <tbody>
                {custData.clusters.map((cl) => (
                  <tr key={cl.cluster} className="border-b border-slate-100">
                    <td className="py-2.5 font-medium text-slate-900">{cl.cluster}</td>
                    <td className="py-2.5 tabular-nums">{cl.customers}</td>
                    <td className="py-2.5 tabular-nums">{cl.avg_recency_days}d</td>
                    <td className="py-2.5 tabular-nums">{cl.avg_frequency}</td>
                    <td className="py-2.5 font-semibold tabular-nums">${cl.avg_spend.toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Churn Risk Table */}
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">ML Churn Prediction Queue</h2>
            <p className="text-xs text-slate-500">
              Algorithm: {churnData.model_metrics.algorithm} · Accuracy: {churnData.model_metrics.accuracy}
            </p>
          </div>
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
          >
            <option value="ALL">All Risk Tiers</option>
            <option value="High">High Risk</option>
            <option value="Medium">Medium Risk</option>
            <option value="Low">Low Risk</option>
          </select>
        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2">Customer</th>
                <th className="py-2">RFM Segment</th>
                <th className="py-2">Orders</th>
                <th className="py-2">Total Spend</th>
                <th className="py-2">Recency</th>
                <th className="py-2">Churn Prob</th>
                <th className="py-2">Risk</th>
                <th className="py-2">History</th>
              </tr>
            </thead>
            <tbody>
              {filteredChurn.slice(0, 25).map((row) => (
                <tr key={row.customer_id} className="border-b border-slate-100">
                  <td className="py-2.5 font-medium text-slate-900">{row.full_name}</td>
                  <td className="py-2.5 text-slate-600">{row.segment}</td>
                  <td className="py-2.5 tabular-nums">{row.frequency}</td>
                  <td className="py-2.5 tabular-nums">${row.total_spend.toLocaleString()}</td>
                  <td className="py-2.5 tabular-nums">{row.recency_days}d</td>
                  <td className="py-2.5 font-semibold tabular-nums">{(row.churn_probability * 100).toFixed(1)}%</td>
                  <td className="py-2.5">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        row.risk_tier === "High"
                          ? "bg-red-100 text-red-700"
                          : row.risk_tier === "Medium"
                            ? "bg-amber-100 text-amber-800"
                            : "bg-emerald-100 text-emerald-700"
                      }`}
                    >
                      {row.risk_tier}
                    </span>
                  </td>
                  <td className="py-2.5">
                    <button
                      onClick={() => void openHistory(row.customer_id)}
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
      </div>

      {historyModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="max-h-[80vh] w-full max-w-xl overflow-y-auto rounded-xl bg-white p-6">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">{historyModal.customer?.full_name} — Orders</h3>
              <button onClick={() => setHistoryModal(null)} className="text-xs text-slate-500 hover:text-slate-900">
                Close
              </button>
            </div>
            <div className="mt-4 space-y-2.5">
              {historyModal.orders?.map((ord: any) => (
                <div key={ord.order_number} className="rounded-lg border border-slate-200 p-3 text-xs">
                  <div className="flex justify-between font-semibold">
                    <span>{ord.order_number}</span>
                    <span>${ord.total_amount}</span>
                  </div>
                  <p className="mt-1 text-slate-500">
                    {ord.items.map((i: any) => `${i.product_name} x${i.quantity}`).join(", ")}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

