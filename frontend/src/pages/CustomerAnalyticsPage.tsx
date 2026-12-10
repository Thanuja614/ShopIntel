import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";
import { MetricStrip, PageHeader, PaginationBar, Panel, StatusBadge, TabBar } from "../components/UiPrimitives";

export const CustomerAnalyticsPage: React.FC = () => {
  const [tab, setTab] = useState("rfm");
  const [custData, setCustData] = useState<any>(null);
  const [churnData, setChurnData] = useState<any>(null);
  const [purchaseData, setPurchaseData] = useState<any>(null);
  const [search, setSearch] = useState("");
  const [riskFilter, setRiskFilter] = useState("ALL");
  const [page, setPage] = useState(1);
  const [historyModal, setHistoryModal] = useState<any>(null);
  const [nboOffer, setNboOffer] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const pageSize = 15;

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [c, ch, pu] = await Promise.all([
        apiRequest("/analytics/customers"),
        apiRequest("/intelligence/churn"),
        apiRequest("/intelligence/purchase-prediction"),
      ]);
      setCustData(c);
      setChurnData(ch);
      setPurchaseData(pu);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load customer intelligence");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const openHistory = async (customerId: number) => {
    const [res, nbo] = await Promise.all([
      apiRequest(`/analytics/customers/${customerId}/history`),
      apiRequest(`/intelligence/next-best-offer/${customerId}`).catch(() => null),
    ]);
    setHistoryModal(res);
    setNboOffer(nbo);
  };

  if (loading) return <LoadingState label="Computing RFM, churn risk, loyalty, and repeat purchase models..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!custData || !churnData || !purchaseData) return null;

  const churnRows = churnData.predictions.filter(
    (p: any) =>
      (riskFilter === "ALL" || p.risk_tier === riskFilter) &&
      (p.full_name.toLowerCase().includes(search.toLowerCase()) ||
        p.email.toLowerCase().includes(search.toLowerCase())),
  );
  const pagedChurn = churnRows.slice((page - 1) * pageSize, page * pageSize);

  const loyaltyRows = purchaseData.customers.filter(
    (p: any) =>
      p.full_name.toLowerCase().includes(search.toLowerCase()) ||
      p.email.toLowerCase().includes(search.toLowerCase()),
  );
  const pagedLoyalty = loyaltyRows.slice((page - 1) * pageSize, page * pageSize);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Customer Purchase & Retention Intelligence"
        subtitle="RFM behavioral segmentation, K-Means clusters, Random Forest churn risk, and Gradient Boosting repeat purchase scoring."
        actions={
          <input
            type="search"
            placeholder="Filter customer name or email..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            className="w-56 rounded border border-slate-300 bg-white px-2.5 py-1 text-xs"
          />
        }
      />

      <MetricStrip
        items={[
          {
            label: "Total Customers",
            value: custData.summary.total_customers.toLocaleString(),
            sublabel: `Repeat rate ${custData.summary.repeat_purchase_rate_pct}%`,
          },
          {
            label: "Avg Projected CLV",
            value: `$${custData.summary.avg_clv.toLocaleString()}`,
            sublabel: `VIP threshold $${purchaseData.model_metrics.vip_spend_threshold}`,
          },
          {
            label: "Avg Loyalty / Retention",
            value: `${purchaseData.model_metrics.avg_loyalty_score} / ${purchaseData.model_metrics.avg_retention_score}`,
            sublabel: `Repeat ML AUC ${purchaseData.model_metrics.roc_auc}`,
          },
          {
            label: "Churn & Inactive Risk",
            value: `${churnData.model_metrics.high_risk_count} High Risk`,
            sublabel: `${purchaseData.model_metrics.inactive_90d_count} inactive ≥90d · Churn AUC ${churnData.model_metrics.roc_auc}`,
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
          { key: "rfm", label: "RFM & Smart Clusters" },
          { key: "churn", label: "Churn Risk ML", badge: churnData.model_metrics.high_risk_count },
          { key: "loyalty", label: "Purchase Prediction & Loyalty" },
          { key: "reengage", label: "Inactive Re-engagement", badge: purchaseData.inactive_customers.length },
        ]}
      />

      {tab === "rfm" && (
        <div className="grid gap-4 lg:grid-cols-12">
          <Panel title="RFM Segment Revenue & Average CLV" className="lg:col-span-6">
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={custData.segments}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="segment" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="total_revenue" fill="#1d4ed8" name="Revenue ($)" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Panel>

          <Panel title="K-Means Smart Behavioral Clusters" className="lg:col-span-6" noPadding>
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Cluster</th>
                  <th className="px-4 py-2 text-right">Buyers</th>
                  <th className="px-4 py-2 text-right">Avg Recency</th>
                  <th className="px-4 py-2 text-right">Avg Orders</th>
                  <th className="px-4 py-2 text-right">Avg Spend</th>
                </tr>
              </thead>
              <tbody>
                {custData.clusters.map((cl: any) => (
                  <tr key={cl.cluster} className="border-b border-slate-100">
                    <td className="px-4 py-2.5 font-medium text-slate-900">{cl.cluster}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{cl.customers}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{cl.avg_recency_days}d</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{cl.avg_frequency}</td>
                    <td className="px-4 py-2.5 text-right font-semibold tabular-nums">
                      ${cl.avg_spend.toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>
        </div>
      )}

      {tab === "churn" && (
        <Panel
          title="Random Forest Churn Risk Scoring"
          subtitle={`Evaluated accuracy: ${churnData.model_metrics.accuracy} · ROC-AUC: ${churnData.model_metrics.roc_auc}`}
          noPadding
          actions={
            <select
              value={riskFilter}
              onChange={(e) => {
                setRiskFilter(e.target.value);
                setPage(1);
              }}
              className="rounded border border-slate-300 bg-white px-2.5 py-1 text-xs"
            >
              <option value="ALL">All Risk Tiers</option>
              <option value="High">High Risk</option>
              <option value="Medium">Medium Risk</option>
              <option value="Low">Low Risk</option>
            </select>
          }
        >
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Customer</th>
                  <th className="px-4 py-2">Segment</th>
                  <th className="px-4 py-2 text-right">Orders</th>
                  <th className="px-4 py-2 text-right">Total Spend</th>
                  <th className="px-4 py-2 text-right">Recency</th>
                  <th className="px-4 py-2 text-right">Churn Prob</th>
                  <th className="px-4 py-2">Tier</th>
                  <th className="px-4 py-2">History</th>
                </tr>
              </thead>
              <tbody>
                {pagedChurn.map((r: any) => (
                  <tr key={r.customer_id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="px-4 py-2 font-medium text-slate-900">{r.full_name}</td>
                    <td className="px-4 py-2 text-slate-600">{r.segment}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{r.frequency}</td>
                    <td className="px-4 py-2 text-right tabular-nums">${r.total_spend.toLocaleString()}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{r.recency_days}d</td>
                    <td className="px-4 py-2 text-right font-semibold tabular-nums">
                      {(r.churn_probability * 100).toFixed(1)}%
                    </td>
                    <td className="px-4 py-2">
                      <StatusBadge tone={r.risk_tier === "High" ? "danger" : r.risk_tier === "Medium" ? "warning" : "success"}>
                        {r.risk_tier}
                      </StatusBadge>
                    </td>
                    <td className="px-4 py-2">
                      <button
                        type="button"
                        onClick={() => void openHistory(r.customer_id)}
                        className="text-blue-600 hover:underline"
                      >
                        Orders
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar page={page} pageSize={pageSize} total={churnRows.length} onPageChange={setPage} />
        </Panel>
      )}

      {tab === "loyalty" && (
        <Panel
          title="Repeat Purchase Probability & Loyalty Scoring"
          subtitle={`Model: ${purchaseData.model_metrics.algorithm} · Accuracy: ${purchaseData.model_metrics.accuracy} · ROC-AUC: ${purchaseData.model_metrics.roc_auc}`}
          noPadding
        >
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Customer</th>
                  <th className="px-4 py-2">Preferred Category</th>
                  <th className="px-4 py-2 text-right">Cadence</th>
                  <th className="px-4 py-2 text-right">Total Spend</th>
                  <th className="px-4 py-2 text-right">Loyalty</th>
                  <th className="px-4 py-2 text-right">Retention</th>
                  <th className="px-4 py-2 text-right">Repeat Prob</th>
                </tr>
              </thead>
              <tbody>
                {pagedLoyalty.map((c: any) => (
                  <tr key={c.customer_id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="px-4 py-2 font-medium text-slate-900">{c.full_name}</td>
                    <td className="px-4 py-2 text-slate-600">{c.preferred_category}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{c.avg_days_between_orders}d</td>
                    <td className="px-4 py-2 text-right font-semibold tabular-nums">${c.total_spend.toLocaleString()}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{c.loyalty_score}/100</td>
                    <td className="px-4 py-2 text-right tabular-nums">{c.retention_score}/100</td>
                    <td className="px-4 py-2 text-right font-semibold text-blue-700 tabular-nums">
                      {(c.repeat_purchase_probability * 100).toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <PaginationBar page={page} pageSize={pageSize} total={loyaltyRows.length} onPageChange={setPage} />
        </Panel>
      )}

      {tab === "reengage" && (
        <Panel
          title="Inactive & At-Risk Win-Back Queue"
          subtitle="Prioritized by historical lifetime spend with category-specific re-engagement actions"
          noPadding
        >
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Customer</th>
                  <th className="px-4 py-2 text-right">Inactive Days</th>
                  <th className="px-4 py-2 text-right">Historical Spend</th>
                  <th className="px-4 py-2">Preference</th>
                  <th className="px-4 py-2">Recommended Action</th>
                </tr>
              </thead>
              <tbody>
                {purchaseData.inactive_customers.map((c: any) => (
                  <tr key={c.customer_id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="px-4 py-2 font-medium text-slate-900">{c.full_name}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{c.recency_days}d</td>
                    <td className="px-4 py-2 text-right font-semibold tabular-nums">${c.total_spend.toLocaleString()}</td>
                    <td className="px-4 py-2 text-slate-600">{c.preferred_category}</td>
                    <td className="px-4 py-2 text-slate-800">{c.reengagement_action}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      {historyModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/45 p-4" role="dialog" aria-modal="true">
          <div className="max-h-[80vh] w-full max-w-xl overflow-y-auto rounded-md border border-slate-200 bg-white p-5 shadow-lg">
            <div className="flex items-center justify-between border-b border-slate-200 pb-2.5">
              <div>
                <h3 className="text-sm font-semibold text-slate-900">{historyModal.customer?.full_name}</h3>
                <p className="text-[11px] text-slate-500">
                  {historyModal.customer?.email} · Segment: {historyModal.customer?.segment || "Unsegmented"}
                </p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setHistoryModal(null);
                  setNboOffer(null);
                }}
                className="rounded border border-slate-200 px-2 py-1 text-xs text-slate-600 hover:bg-slate-50"
              >
                Close
              </button>
            </div>
            {nboOffer && (
              <div className="mt-3 rounded border border-blue-200 bg-blue-50/60 p-3 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-blue-950">
                    Next-Best-Offer: {nboOffer.offer.action_type}
                  </span>
                  <StatusBadge tone="info">
                    {nboOffer.offer.recommended_discount_pct}% Offer · {nboOffer.offer.channel}
                  </StatusBadge>
                </div>
                <p className="mt-1 text-slate-700">{nboOffer.offer.rationale}</p>
                {nboOffer.recommended_products?.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {nboOffer.recommended_products.slice(0, 3).map((prod: any) => (
                      <span
                        key={prod.product_id}
                        className="rounded border border-blue-200 bg-white px-2 py-0.5 text-[11px] text-slate-700"
                      >
                        {prod.name} (${prod.unit_price})
                      </span>
                    ))}
                  </div>
                )}
              </div>
            )}
            <div className="mt-3 space-y-2">
              {historyModal.orders?.map((ord: any) => (
                <div key={ord.order_number} className="rounded border border-slate-200 p-2.5 text-xs">
                  <div className="flex justify-between font-semibold text-slate-900">
                    <span className="font-mono text-[11px]">{ord.order_number}</span>
                    <span className="tabular-nums">${ord.total_amount}</span>
                  </div>
                  <p className="mt-1 text-slate-600">
                    {ord.items.map((i: any) => `${i.product_name} ×${i.quantity}`).join(", ")}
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
