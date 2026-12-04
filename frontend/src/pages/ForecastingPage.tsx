import React, { useCallback, useEffect, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, KpiCard, LoadingState } from "../components/DataState";

export const ForecastingPage: React.FC = () => {
  const [horizon, setHorizon] = useState(30);
  const [forecast, setForecast] = useState<any>(null);
  const [anomalies, setAnomalies] = useState<any>(null);
  const [priceChange, setPriceChange] = useState(0);
  const [discountPct, setDiscountPct] = useState(10);
  const [mktChange, setMktChange] = useState(15);
  const [simResult, setSimResult] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [fc, anom] = await Promise.all([
        apiRequest(`/intelligence/forecast?horizon_days=${horizon}`),
        apiRequest("/intelligence/anomalies"),
      ]);
      setForecast(fc);
      setAnomalies(anom);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load forecasts");
    } finally {
      setLoading(false);
    }
  }, [horizon]);

  useEffect(() => {
    void load();
  }, [load]);

  const runSimulator = async () => {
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

  useEffect(() => {
    void runSimulator();
  }, []);

  if (loading) return <LoadingState label="Training and comparing ML forecasting models..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!forecast) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Sales Forecasting, Anomalies &amp; What-If Simulator
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Compares Ridge, Random Forest, Gradient Boosting, and XGBoost on holdout validation.
          </p>
        </div>
        <select
          value={horizon}
          onChange={(e) => setHorizon(Number(e.target.value))}
          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium"
        >
          <option value={14}>14-Day Horizon</option>
          <option value={30}>30-Day Horizon</option>
          <option value={60}>60-Day Horizon</option>
          <option value={90}>90-Day Horizon</option>
        </select>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard label="Winning ML Model" value={forecast.selected_model || "N/A"} />
        <KpiCard
          label="Prediction Confidence"
          value={`${forecast.metrics?.confidence_score ?? 0}%`}
          sublabel={`MAPE ${forecast.metrics?.mape_pct ?? 0}%`}
        />
        <KpiCard
          label="Projected 90d Revenue"
          value={`$${(forecast.metrics?.projected_90d_revenue ?? 0).toLocaleString()}`}
          delta={forecast.metrics?.projected_growth_pct}
        />
        <KpiCard
          label="Sales Anomalies Detected"
          value={String(anomalies?.summary?.anomaly_count ?? 0)}
          sublabel="IsolationForest + Z-score"
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Forward Daily Revenue Forecast ($)</h2>
          <div className="mt-4 h-68">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={forecast.daily_forecast}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="predicted_revenue" stroke="#2563eb" strokeWidth={2} dot={false} name="Predicted" />
                <Line type="monotone" dataKey="upper_bound" stroke="#94a3b8" strokeDasharray="4 4" dot={false} name="Upper 80%" />
                <Line type="monotone" dataKey="lower_bound" stroke="#cbd5e1" strokeDasharray="4 4" dot={false} name="Lower 80%" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Holdout Backtest: Actual vs Predicted</h2>
          <div className="mt-4 h-68">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={forecast.actual_vs_predicted}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="actual" stroke="#0f172a" strokeWidth={2} dot={false} name="Actual" />
                <Line type="monotone" dataKey="predicted" stroke="#0d9488" strokeWidth={2} dot={false} name="Predicted" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Model Comparison & What-If Simulator */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Model Evaluation Benchmark</h2>
          <table className="mt-3 w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2">Model</th>
                <th className="py-2">MAE</th>
                <th className="py-2">RMSE</th>
                <th className="py-2">MAPE %</th>
              </tr>
            </thead>
            <tbody>
              {forecast.model_comparison?.map((m: any) => (
                <tr key={m.model} className="border-b border-slate-100">
                  <td className="py-2 font-medium text-slate-900">
                    {m.model} {m.model === forecast.selected_model && "★"}
                  </td>
                  <td className="py-2 tabular-nums">${m.mae}</td>
                  <td className="py-2 tabular-nums">${m.rmse}</td>
                  <td className="py-2 tabular-nums">{m.mape_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>

          <h3 className="mt-6 text-xs font-semibold tracking-wide text-slate-500 uppercase">Recent Sales Anomalies</h3>
          <div className="mt-2 space-y-2">
            {anomalies?.anomalies?.slice(0, 4).map((a: any) => (
              <div key={a.date} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-xs">
                <span className="font-semibold text-slate-900">
                  {a.date} · {a.direction}
                </span>
                <p className="mt-0.5 text-slate-600">{a.explanation}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">What-If Business Simulator</h2>
          <p className="mt-1 text-xs text-slate-500">
            Adjust pricing, promotional discounts, and marketing spend to model projected outcomes.
          </p>
          <div className="mt-4 space-y-3 text-xs">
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
                className="w-full"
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
                className="w-full"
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
                className="w-full"
              />
            </div>
            <button
              onClick={runSimulator}
              className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Simulate Scenario
            </button>
          </div>

          {simResult && (
            <div className="mt-4 grid grid-cols-2 gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
              <div>
                <span className="text-slate-500">Projected Revenue</span>
                <p className="text-base font-bold text-slate-900 tabular-nums">
                  ${simResult.projected.revenue.toLocaleString()}
                </p>
                <span className="text-emerald-700">{simResult.projected.revenue_delta_pct}% vs baseline</span>
              </div>
              <div>
                <span className="text-slate-500">Projected Gross Profit</span>
                <p className="text-base font-bold text-slate-900 tabular-nums">
                  ${simResult.projected.gross_profit.toLocaleString()}
                </p>
                <span className="text-slate-600">Margin {simResult.projected.gross_margin_pct}%</span>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

