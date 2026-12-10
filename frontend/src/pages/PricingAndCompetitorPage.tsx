import React, { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";
import { MetricStrip, PageHeader, PaginationBar, Panel, StatusBadge, TabBar } from "../components/UiPrimitives";

export const PricingAndCompetitorPage: React.FC = () => {
  const [tab, setTab] = useState("pricing");
  const [pricing, setPricing] = useState<any>(null);
  const [competitors, setCompetitors] = useState<any>(null);
  const [compFilter, setCompFilter] = useState("");
  const [page, setPage] = useState(1);
  const [priceChange, setPriceChange] = useState(0);
  const [discountPct, setDiscountPct] = useState(10);
  const [mktChange, setMktChange] = useState(15);
  const [simResult, setSimResult] = useState<any>(null);
  const [skuOpt, setSkuOpt] = useState<any>(null);
  const [skuElasticity, setSkuElasticity] = useState(-1.4);
  const [skuOptLoading, setSkuOptLoading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const pageSize = 15;

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const qs = compFilter ? `?competitor_name=${encodeURIComponent(compFilter)}` : "";
      const [pr, co] = await Promise.all([
        apiRequest("/analytics/pricing"),
        apiRequest(`/analytics/competitors${qs}`),
      ]);
      setPricing(pr);
      setCompetitors(co);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load pricing & competitor data");
    } finally {
      setLoading(false);
    }
  }, [compFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const runSim = async () => {
    const res = await apiRequest("/intelligence/what-if", {
      method: "POST",
      body: JSON.stringify({
        price_change_pct: priceChange,
        discount_pct: discountPct,
        marketing_budget_change_pct: mktChange,
      }),
    });
    setSimResult(res);
  };

  const runSkuOptimizer = async (productId: number, elasticityValue = skuElasticity) => {
    setSkuOptLoading(true);
    try {
      const res = await apiRequest("/intelligence/optimize-sku-price", {
        method: "POST",
        body: JSON.stringify({
          product_id: productId,
          price_elasticity: elasticityValue,
        }),
      });
      setSkuOpt(res);
    } finally {
      setSkuOptLoading(false);
    }
  };

  useEffect(() => {
    void runSim();
  }, []);

  if (loading) return <LoadingState label="Analyzing price elasticity and competitor market index..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!pricing || !competitors) return null;

  const compRows = competitors.product_comparisons || [];
  const pagedComp = compRows.slice((page - 1) * pageSize, page * pageSize);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Smart Pricing & Competitor Intelligence"
        subtitle="Empirical price sensitivity, discount tier margins, competitor price indexing, and scenario modeling."
      />

      <MetricStrip
        items={[
          {
            label: "Market Price Index",
            value: String(competitors.summary.avg_price_index),
            sublabel: `${competitors.summary.cheaper_than_market_pct}% of SKUs ≤ market`,
          },
          {
            label: "Avg Gross Margin",
            value: `${pricing.summary.avg_gross_margin_pct}%`,
            sublabel: `Est. elasticity ${pricing.summary.avg_estimated_elasticity}`,
          },
          {
            label: "Repricing Opportunities",
            value: String(pricing.summary.repricing_candidates),
            sublabel: `${pricing.summary.price_changes_recorded} historical changes`,
          },
          {
            label: "Competitor Stockouts",
            value: String(competitors.summary.stockout_opportunities),
            sublabel: `Across ${competitors.summary.competitors_count} tracked rivals`,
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
          { key: "pricing", label: "Smart Pricing & Elasticity" },
          { key: "competitors", label: "Competitor Intelligence", badge: competitors.summary.tracked_listings },
          { key: "history", label: "Historical Price Ledger" },
          { key: "simulator", label: "What-If Margin Simulator" },
        ]}
      />

      {tab === "pricing" && (
        <div className="space-y-4">
          <Panel title="Discount Tier Effectiveness & Margin Impact" noPadding>
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Discount Tier</th>
                  <th className="px-4 py-2 text-right">Line Items</th>
                  <th className="px-4 py-2 text-right">Units Sold</th>
                  <th className="px-4 py-2 text-right">Revenue</th>
                  <th className="px-4 py-2 text-right">Net Margin</th>
                </tr>
              </thead>
              <tbody>
                {pricing.discount_effectiveness.map((t: any) => (
                  <tr key={t.tier} className="border-b border-slate-100">
                    <td className="px-4 py-2.5 font-medium text-slate-900">{t.tier}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{t.line_items}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{t.units}</td>
                    <td className="px-4 py-2.5 text-right font-semibold tabular-nums">${t.revenue.toLocaleString()}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{t.margin_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>

          <Panel title="Suggested Pricing Scenarios by SKU" noPadding>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                    <th className="px-4 py-2">Product</th>
                    <th className="px-4 py-2 text-right">Current</th>
                    <th className="px-4 py-2 text-right">Market Avg</th>
                    <th className="px-4 py-2 text-right">Elasticity</th>
                    <th className="px-4 py-2 text-right">Suggested</th>
                    <th className="px-4 py-2">Strategy</th>
                    <th className="px-4 py-2 text-right">Proj Rev Δ</th>
                    <th className="px-4 py-2 text-right">Optimizer</th>
                  </tr>
                </thead>
                <tbody>
                  {pricing.sku_pricing.slice(0, 18).map((s: any) => (
                    <tr key={s.product_id} className="border-b border-slate-100 hover:bg-slate-50">
                      <td className="px-4 py-2 font-medium text-slate-900">{s.name}</td>
                      <td className="px-4 py-2 text-right tabular-nums">${s.current_price}</td>
                      <td className="px-4 py-2 text-right tabular-nums">${s.competitor_avg_price}</td>
                      <td className="px-4 py-2 text-right tabular-nums">{s.estimated_elasticity}</td>
                      <td className="px-4 py-2 text-right font-semibold text-blue-700 tabular-nums">${s.suggested_price}</td>
                      <td className="px-4 py-2 text-slate-600">{s.recommended_strategy}</td>
                      <td className="px-4 py-2 text-right tabular-nums">
                        {s.projected_revenue_delta_pct >= 0 ? "+" : ""}
                        {s.projected_revenue_delta_pct}%
                      </td>
                      <td className="px-4 py-2 text-right">
                        <button
                          type="button"
                          onClick={() => void runSkuOptimizer(s.product_id)}
                          className="rounded border border-slate-300 px-2 py-0.5 text-[11px] font-medium text-slate-700 hover:bg-slate-100"
                        >
                          Simulate Curve
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>

          {(skuOpt || skuOptLoading) && (
            <Panel
              title={
                skuOpt
                  ? `SKU Profit Optimization Curve — ${skuOpt.product.name} (${skuOpt.product.sku})`
                  : "Simulating SKU Elasticity Curve..."
              }
              subtitle={
                skuOpt
                  ? `Optimal price $${skuOpt.recommendation.optimal_price} (${skuOpt.recommendation.price_delta_pct >= 0 ? "+" : ""}${skuOpt.recommendation.price_delta_pct}%) · Expected Margin ${skuOpt.recommendation.expected_margin_pct}% · Profit Uplift $${skuOpt.recommendation.profit_uplift}`
                  : undefined
              }
              actions={
                skuOpt && (
                  <div className="flex items-center gap-2 text-xs">
                    <label className="text-slate-500">Elasticity:</label>
                    <input
                      type="number"
                      step="0.1"
                      min={-3.5}
                      max={-0.2}
                      value={skuElasticity}
                      onChange={(e) => {
                        const val = Number(e.target.value);
                        setSkuElasticity(val);
                        void runSkuOptimizer(skuOpt.product.product_id, val);
                      }}
                      className="w-20 rounded border border-slate-300 px-2 py-0.5 text-right tabular-nums"
                    />
                  </div>
                )
              }
            >
              {skuOptLoading ? (
                <p className="text-xs text-slate-500">Computing candidate price scenarios...</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 text-[11px] font-medium text-slate-500">
                        <th className="py-1.5 pr-3">Price Δ</th>
                        <th className="py-1.5 pr-3 text-right">Candidate Price</th>
                        <th className="py-1.5 pr-3 text-right">Proj Units</th>
                        <th className="py-1.5 pr-3 text-right">Proj Revenue</th>
                        <th className="py-1.5 pr-3 text-right">Proj Profit</th>
                        <th className="py-1.5 text-right">Margin %</th>
                      </tr>
                    </thead>
                    <tbody>
                      {skuOpt.scenario_curve.map((pt: any) => (
                        <tr
                          key={pt.price_delta_pct}
                          className={`border-b border-slate-100 ${
                            pt.price_delta_pct === skuOpt.recommendation.price_delta_pct ? "bg-emerald-50/70 font-semibold" : ""
                          }`}
                        >
                          <td className="py-1.5 pr-3 tabular-nums">
                            {pt.price_delta_pct > 0 ? `+${pt.price_delta_pct}` : pt.price_delta_pct}%
                          </td>
                          <td className="py-1.5 pr-3 text-right tabular-nums">${pt.candidate_price}</td>
                          <td className="py-1.5 pr-3 text-right tabular-nums">{pt.projected_units}</td>
                          <td className="py-1.5 pr-3 text-right tabular-nums">${pt.projected_revenue.toLocaleString()}</td>
                          <td className="py-1.5 pr-3 text-right tabular-nums">${pt.projected_profit.toLocaleString()}</td>
                          <td className="py-1.5 text-right tabular-nums">{pt.margin_pct}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Panel>
          )}
        </div>
      )}

      {tab === "competitors" && (
        <div className="space-y-4">
          <div className="grid gap-4 lg:grid-cols-12">
            <Panel title="Category Price Benchmark ($)" className="lg:col-span-6">
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={competitors.category_comparison}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="category" tick={{ fontSize: 10 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="our_avg_price" fill="#1d4ed8" name="ShopIntel Avg ($)" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="competitor_avg_price" fill="#94a3b8" name="Competitor Avg ($)" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Panel>

            <Panel title="Market Opportunities & Alerts" className="lg:col-span-6">
              <div className="space-y-2">
                {competitors.opportunities.slice(0, 5).map((op: any, i: number) => (
                  <div key={i} className="rounded border border-slate-200 bg-slate-50 p-2.5 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-900">{op.product_name}</span>
                      <StatusBadge tone={op.type === "Competitor Stockout" ? "success" : "warning"}>
                        {op.type}
                      </StatusBadge>
                    </div>
                    <p className="mt-1 text-slate-600">{op.detail}</p>
                  </div>
                ))}
              </div>
            </Panel>
          </div>

          <Panel
            title="Competitor SKU Comparison Matrix"
            noPadding
            actions={
              <select
                value={compFilter}
                onChange={(e) => {
                  setCompFilter(e.target.value);
                  setPage(1);
                }}
                className="rounded border border-slate-300 bg-white px-2.5 py-1 text-xs"
              >
                <option value="">All Competitors</option>
                {competitors.competitor_profiles.map((c: any) => (
                  <option key={c.competitor_name} value={c.competitor_name}>
                    {c.competitor_name}
                  </option>
                ))}
              </select>
            }
          >
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                    <th className="px-4 py-2">Our Product</th>
                    <th className="px-4 py-2">Competitor</th>
                    <th className="px-4 py-2 text-right">Our Price</th>
                    <th className="px-4 py-2 text-right">Rival Eff. Price</th>
                    <th className="px-4 py-2 text-right">Gap %</th>
                    <th className="px-4 py-2">Position</th>
                    <th className="px-4 py-2">Stock</th>
                  </tr>
                </thead>
                <tbody>
                  {pagedComp.map((r: any) => (
                    <tr key={r.id} className="border-b border-slate-100 hover:bg-slate-50">
                      <td className="px-4 py-2 font-medium text-slate-900">{r.our_product_name}</td>
                      <td className="px-4 py-2 text-slate-600">{r.competitor_name}</td>
                      <td className="px-4 py-2 text-right tabular-nums">${r.our_price}</td>
                      <td className="px-4 py-2 text-right tabular-nums">${r.effective_competitor_price}</td>
                      <td className="px-4 py-2 text-right font-semibold tabular-nums">
                        {r.price_gap_pct >= 0 ? "+" : ""}
                        {r.price_gap_pct}%
                      </td>
                      <td className="px-4 py-2">
                        <StatusBadge
                          tone={
                            r.position === "Price Leader"
                              ? "success"
                              : r.position === "Premium Priced"
                                ? "warning"
                                : "neutral"
                          }
                        >
                          {r.position}
                        </StatusBadge>
                      </td>
                      <td className="px-4 py-2 text-slate-600">{r.availability_status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <PaginationBar page={page} pageSize={pageSize} total={compRows.length} onPageChange={setPage} />
          </Panel>
        </div>
      )}

      {tab === "history" && (
        <Panel title="Historical Price Change Log" noPadding>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                <th className="px-4 py-2">Product</th>
                <th className="px-4 py-2 text-right">Previous Price</th>
                <th className="px-4 py-2 text-right">New Price</th>
                <th className="px-4 py-2 text-right">Change %</th>
                <th className="px-4 py-2">Reason</th>
              </tr>
            </thead>
            <tbody>
              {pricing.price_history.map((h: any) => (
                <tr key={h.id} className="border-b border-slate-100">
                  <td className="px-4 py-2 font-medium text-slate-900">{h.product_name}</td>
                  <td className="px-4 py-2 text-right tabular-nums">${h.old_price}</td>
                  <td className="px-4 py-2 text-right font-semibold tabular-nums">${h.new_price}</td>
                  <td className="px-4 py-2 text-right tabular-nums">
                    {h.change_pct >= 0 ? "+" : ""}
                    {h.change_pct}%
                  </td>
                  <td className="px-4 py-2 text-slate-600">{h.change_reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      )}

      {tab === "simulator" && (
        <Panel
          title="What-If Margin & Revenue Simulator"
          subtitle="Constant-elasticity demand sensitivity & historical ROAS modeling"
        >
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="space-y-4 text-xs">
              <div>
                <div className="flex justify-between font-medium">
                  <span>List Price Adjustment</span>
                  <span className="tabular-nums">{priceChange > 0 ? `+${priceChange}` : priceChange}%</span>
                </div>
                <input
                  type="range"
                  min={-25}
                  max={25}
                  value={priceChange}
                  onChange={(e) => setPriceChange(Number(e.target.value))}
                  className="mt-1 w-full"
                />
              </div>
              <div>
                <div className="flex justify-between font-medium">
                  <span>Promotional Discount</span>
                  <span className="tabular-nums">{discountPct}%</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={40}
                  value={discountPct}
                  onChange={(e) => setDiscountPct(Number(e.target.value))}
                  className="mt-1 w-full"
                />
              </div>
              <div>
                <div className="flex justify-between font-medium">
                  <span>Marketing Budget Change</span>
                  <span className="tabular-nums">{mktChange > 0 ? `+${mktChange}` : mktChange}%</span>
                </div>
                <input
                  type="range"
                  min={-50}
                  max={100}
                  value={mktChange}
                  onChange={(e) => setMktChange(Number(e.target.value))}
                  className="mt-1 w-full"
                />
              </div>
              <button
                type="button"
                onClick={runSim}
                className="rounded bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
              >
                Run Simulation
              </button>
            </div>

            {simResult && (
              <div className="grid grid-cols-2 gap-3 rounded border border-slate-200 bg-slate-50 p-4 text-xs">
                <div>
                  <span className="text-slate-500">Projected Revenue</span>
                  <p className="mt-1 text-lg font-semibold text-slate-900 tabular-nums">
                    ${simResult.projected.revenue.toLocaleString()}
                  </p>
                  <span className="text-emerald-700">{simResult.projected.revenue_delta_pct}% vs baseline</span>
                </div>
                <div>
                  <span className="text-slate-500">Projected Gross Profit</span>
                  <p className="mt-1 text-lg font-semibold text-slate-900 tabular-nums">
                    ${simResult.projected.gross_profit.toLocaleString()}
                  </p>
                  <span className="text-slate-600">Margin {simResult.projected.gross_margin_pct}%</span>
                </div>
                <div className="col-span-2 border-t border-slate-200 pt-2 text-[11px] text-slate-500">
                  Assumptions: Elasticity {simResult.assumptions.price_elasticity} · Historical ROAS{" "}
                  {simResult.assumptions.historical_blended_roas}x
                </div>
              </div>
            )}
          </div>
        </Panel>
      )}
    </div>
  );
};

