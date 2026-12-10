import React, { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";
import { ConfirmDialog, MetricStrip, PageHeader, Panel, StatusBadge, TabBar } from "../components/UiPrimitives";

export const InventoryPage: React.FC = () => {
  const [tab, setTab] = useState("stock");
  const [invData, setInvData] = useState<any>(null);
  const [supData, setSupData] = useState<any>(null);
  const [confirmTarget, setConfirmTarget] = useState<{ productId: number; name: string; qty: number } | null>(null);
  const [restockMsg, setRestockMsg] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [inv, sup] = await Promise.all([
        apiRequest("/analytics/inventory"),
        apiRequest("/analytics/suppliers"),
      ]);
      setInvData(inv);
      setSupData(sup);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load inventory & supplier analytics");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const executeRestock = async () => {
    if (!confirmTarget) return;
    const qty = Math.max(confirmTarget.qty, 25);
    await apiRequest("/catalog/inventory/adjust", {
      method: "POST",
      body: JSON.stringify({ product_id: confirmTarget.productId, change_qty: qty, reason: "restock_po" }),
    });
    setRestockMsg(`Restocked ${confirmTarget.name} (+${qty} units) and logged inventory movement.`);
    setConfirmTarget(null);
    void load();
  };

  if (loading) return <LoadingState label="Evaluating stock velocity and supplier lead times..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!invData || !supData) return null;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Inventory Planning & Supplier Performance"
        subtitle="Demand-adjusted days of supply, low-stock alerts, overstock identification, and vendor reliability scoring."
      />

      {restockMsg && (
        <div className="rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
          {restockMsg}
        </div>
      )}

      <MetricStrip
        items={[
          { label: "Tracked SKUs", value: String(invData.summary.total_skus), sublabel: `Cost value $${invData.summary.total_inventory_cost_value.toLocaleString()}` },
          { label: "Low-Stock Alerts", value: String(invData.summary.low_stock_count), sublabel: `${invData.summary.overstock_count} overstock SKUs` },
          { label: "Avg Inventory Turnover", value: `${invData.summary.avg_turnover_ratio}x`, sublabel: "Annualized stock turn" },
          {
            label: "Supplier Reliability",
            value: `${supData.summary.avg_reliability_pct}%`,
            sublabel: `Avg lead ${supData.summary.avg_lead_time_days}d · ${supData.summary.at_risk_suppliers} delay risk`,
          },
        ]}
      />

      <TabBar
        active={tab}
        onChange={setTab}
        tabs={[
          { key: "stock", label: "Stock & Restock Planning", badge: invData.summary.low_stock_count },
          { key: "suppliers", label: "Supplier Performance", badge: supData.summary.total_suppliers },
        ]}
      />

      {tab === "stock" && (
        <Panel title="SKU Inventory Health & Restock Queue" noPadding>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">SKU</th>
                  <th className="px-4 py-2">Product</th>
                  <th className="px-4 py-2 text-right">On Hand</th>
                  <th className="px-4 py-2 text-right">30d Sold</th>
                  <th className="px-4 py-2 text-right">Days Supply</th>
                  <th className="px-4 py-2 text-right">Turnover</th>
                  <th className="px-4 py-2">Status</th>
                  <th className="px-4 py-2 text-right">Restock Qty</th>
                  <th className="px-4 py-2">Action</th>
                </tr>
              </thead>
              <tbody>
                {invData.items.slice(0, 25).map((item: any) => (
                  <tr key={item.product_id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="px-4 py-2 font-mono text-[11px] text-slate-500">{item.sku}</td>
                    <td className="px-4 py-2 font-medium text-slate-900">{item.name}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{item.quantity_on_hand}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{item.sold_last_30d}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{item.days_of_supply}d</td>
                    <td className="px-4 py-2 text-right tabular-nums">{item.turnover_ratio}x</td>
                    <td className="px-4 py-2">
                      <StatusBadge
                        tone={item.status === "low_stock" ? "danger" : item.status === "overstock" ? "warning" : "success"}
                      >
                        {item.status.replace("_", " ")}
                      </StatusBadge>
                    </td>
                    <td className="px-4 py-2 text-right font-semibold tabular-nums">{item.suggested_restock_qty}</td>
                    <td className="px-4 py-2">
                      {item.suggested_restock_qty > 0 && (
                        <button
                          type="button"
                          onClick={() =>
                            setConfirmTarget({
                              productId: item.product_id,
                              name: item.name,
                              qty: item.suggested_restock_qty,
                            })
                          }
                          className="rounded bg-slate-900 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-slate-800"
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
        </Panel>
      )}

      {tab === "suppliers" && (
        <Panel title="Supplier Comparison & Supply Delay Identification" noPadding>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Supplier</th>
                  <th className="px-4 py-2 text-right">Lead Time</th>
                  <th className="px-4 py-2 text-right">Reliability</th>
                  <th className="px-4 py-2 text-right">SKUs</th>
                  <th className="px-4 py-2 text-right">COGS Spend</th>
                  <th className="px-4 py-2 text-right">Return %</th>
                  <th className="px-4 py-2 text-right">Reorder Units</th>
                  <th className="px-4 py-2 text-right">Est. PO Cost</th>
                  <th className="px-4 py-2 text-right">Score</th>
                  <th className="px-4 py-2">Risk</th>
                </tr>
              </thead>
              <tbody>
                {supData.suppliers.map((s: any) => (
                  <tr key={s.supplier_id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="px-4 py-2.5 font-medium text-slate-900">{s.name}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{s.lead_time_days}d</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{s.reliability_score_pct}%</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{s.sku_count}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">${s.purchase_cogs_value.toLocaleString()}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{s.return_rate_pct}%</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{s.recommended_reorder_units ?? 0}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">
                      ${Number(s.estimated_po_cost ?? 0).toLocaleString()}
                    </td>
                    <td className="px-4 py-2.5 text-right font-semibold tabular-nums">{s.performance_score}</td>
                    <td className="px-4 py-2.5">
                      <StatusBadge
                        tone={s.status === "Delay Risk" ? "danger" : s.status === "Watch" ? "warning" : "success"}
                      >
                        {s.status}
                      </StatusBadge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      <ConfirmDialog
        open={confirmTarget !== null}
        title="Confirm Inventory Restock Order"
        description={
          confirmTarget
            ? `Approve +${Math.max(confirmTarget.qty, 25)} units restock for ${confirmTarget.name}? This updates live stock levels and writes to the inventory ledger.`
            : ""
        }
        confirmLabel="Approve Restock"
        onConfirm={() => void executeRestock()}
        onCancel={() => setConfirmTarget(null)}
      />
    </div>
  );
};

export const MarketingPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [statusMsg, setStatusMsg] = useState("");
  const [errorMsg, setErrorMsg] = useState("");

  const loadMarketing = () => {
    setLoading(true);
    apiRequest("/analytics/marketing")
      .then(setData)
      .catch((err) => setErrorMsg(err instanceof Error ? err.message : "Failed to load marketing data"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadMarketing();
  }, []);

  const updateCampaignStatus = async (campaignId: number, name: string, status: string) => {
    setErrorMsg("");
    try {
      await apiRequest(`/commerce/campaigns/${campaignId}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      setStatusMsg(`Campaign "${name}" updated to ${status}.`);
      loadMarketing();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to update campaign status");
    }
  };

  if (loading || !data) return <LoadingState label="Computing campaign ROI, ROAS, CAC, and segment attribution..." />;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Advanced Marketing Intelligence"
        subtitle="Campaign ROI, customer segment attribution, conversion efficiency, and promotional discount impact."
      />

      {errorMsg && (
        <div className="rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">{errorMsg}</div>
      )}
      {statusMsg && (
        <div className="rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
          {statusMsg}
        </div>
      )}

      <MetricStrip
        items={[
          { label: "Total Ad Spend", value: `$${data.summary.total_spend.toLocaleString()}` },
          { label: "Attributed Revenue", value: `$${data.summary.total_attributed_revenue.toLocaleString()}` },
          { label: "Blended ROI", value: `${data.summary.overall_roi_pct}%` },
          { label: "Blended CAC", value: `$${data.summary.blended_cac}` },
        ]}
      />

      <div className="grid gap-4 lg:grid-cols-12">
        <Panel title="Campaign Spend vs Attributed Revenue" className="lg:col-span-7">
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.campaigns}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="spend" fill="#94a3b8" name="Spend ($)" radius={[3, 3, 0, 0]} />
                <Bar dataKey="attributed_revenue" fill="#1d4ed8" name="Revenue ($)" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel title="Campaign Attribution by Customer Segment" className="lg:col-span-5" noPadding>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                <th className="px-4 py-2">Segment</th>
                <th className="px-4 py-2 text-right">Orders</th>
                <th className="px-4 py-2 text-right">Attributed Rev</th>
              </tr>
            </thead>
            <tbody>
              {(data.campaign_segments || []).map((s: any) => (
                <tr key={s.segment} className="border-b border-slate-100">
                  <td className="px-4 py-2 font-medium text-slate-900">{s.segment}</td>
                  <td className="px-4 py-2 text-right tabular-nums">{s.orders}</td>
                  <td className="px-4 py-2 text-right font-semibold tabular-nums">${s.revenue.toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="grid grid-cols-2 gap-3 border-t border-slate-200 p-4 text-xs">
            <div>
              <span className="text-slate-500">Discounted AOV</span>
              <p className="font-semibold text-slate-900 tabular-nums">${data.discount_impact.discounted_aov}</p>
            </div>
            <div>
              <span className="text-slate-500">Full-Price AOV</span>
              <p className="font-semibold text-slate-900 tabular-nums">${data.discount_impact.full_price_aov}</p>
            </div>
          </div>
        </Panel>
      </div>

      <Panel title="Campaign Comparison Matrix" noPadding>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                <th className="px-4 py-2">Campaign</th>
                <th className="px-4 py-2">Channel</th>
                <th className="px-4 py-2 text-right">Spend</th>
                <th className="px-4 py-2 text-right">Revenue</th>
                <th className="px-4 py-2 text-right">ROAS</th>
                <th className="px-4 py-2 text-right">ROI %</th>
                <th className="px-4 py-2 text-right">CAC</th>
                <th className="px-4 py-2 text-right">Conv %</th>
                <th className="px-4 py-2">Status Control</th>
              </tr>
            </thead>
            <tbody>
              {data.campaigns.map((c: any) => (
                <tr key={c.id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="px-4 py-2.5 font-medium text-slate-900">{c.name}</td>
                  <td className="px-4 py-2.5 capitalize text-slate-600">{c.channel.replace("_", " ")}</td>
                  <td className="px-4 py-2.5 text-right tabular-nums">${c.spend.toLocaleString()}</td>
                  <td className="px-4 py-2.5 text-right font-semibold tabular-nums">${c.attributed_revenue.toLocaleString()}</td>
                  <td className="px-4 py-2.5 text-right tabular-nums">{c.roas}x</td>
                  <td className="px-4 py-2.5 text-right text-emerald-700 tabular-nums">{c.roi_pct}%</td>
                  <td className="px-4 py-2.5 text-right tabular-nums">${c.cac}</td>
                  <td className="px-4 py-2.5 text-right tabular-nums">{c.conversion_rate_pct}%</td>
                  <td className="px-4 py-2.5">
                    <select
                      aria-label={`Status for ${c.name}`}
                      value={c.status}
                      onChange={(e) => void updateCampaignStatus(c.id, c.name, e.target.value)}
                      className="rounded border border-slate-300 bg-white px-2 py-1 text-[11px] capitalize"
                    >
                      <option value="active">active</option>
                      <option value="paused">paused</option>
                      <option value="completed">completed</option>
                      <option value="draft">draft</option>
                    </select>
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
