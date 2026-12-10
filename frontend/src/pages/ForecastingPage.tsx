import React, { useCallback, useEffect, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";
import { MetricStrip, PageHeader, Panel, StatusBadge } from "../components/UiPrimitives";

export const ForecastingPage: React.FC = () => {
  const [horizon, setHorizon] = useState(30);
  const [forecast, setForecast] = useState<any>(null);
  const [anomalies, setAnomalies] = useState<any>(null);
  const [backtest, setBacktest] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [fc, anom, bt] = await Promise.all([
        apiRequest(`/intelligence/forecast?horizon_days=${horizon}`),
        apiRequest("/intelligence/anomalies"),
        apiRequest("/intelligence/forecast/backtest").catch(() => null),
      ]);
      setForecast(fc);
      setAnomalies(anom);
      setBacktest(bt);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load forecasting models");
    } finally {
      setLoading(false);
    }
  }, [horizon]);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState label="Evaluating Ridge, Random Forest, Gradient Boosting & XGBoost..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!forecast) return null;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Sales Forecasting & Anomaly Detection"
        subtitle="Multi-horizon revenue prediction with dynamic holdout model selection and IsolationForest anomaly detection."
        actions={
          <select
            value={horizon}
            onChange={(e) => setHorizon(Number(e.target.value))}
            className="rounded border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium"
          >
            <option value={14}>14-Day Horizon</option>
            <option value={30}>30-Day Horizon</option>
            <option value={60}>60-Day Horizon</option>
            <option value={90}>90-Day Horizon</option>
          </select>
        }
      />

      <MetricStrip
        items={[
          { label: "Selected Model", value: forecast.selected_model || "N/A", sublabel: `${forecast.metrics?.training_days ?? 0} training days` },
          {
            label: "Prediction Confidence",
            value: `${forecast.metrics?.confidence_score ?? 0}%`,
            sublabel: `Holdout MAPE ${forecast.metrics?.mape_pct ?? 0}%`,
          },
          {
            label: "Projected 90d Revenue",
            value: `$${(forecast.metrics?.projected_90d_revenue ?? 0).toLocaleString()}`,
            delta: forecast.metrics?.projected_growth_pct,
          },
          {
            label: "Detected Anomalies",
            value: String(anomalies?.summary?.anomaly_count ?? 0),
            sublabel: `Mean daily $${anomalies?.summary?.mean_daily_revenue ?? 0}`,
          },
        ]}
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Forward Daily Revenue Forecast ($)" subtitle="Includes 80% confidence interval bounds">
          <div className="h-68">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={forecast.daily_forecast}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="predicted_revenue" stroke="#1d4ed8" strokeWidth={2} dot={false} name="Predicted" />
                <Line type="monotone" dataKey="upper_bound" stroke="#94a3b8" strokeDasharray="4 4" dot={false} name="Upper 80%" />
                <Line type="monotone" dataKey="lower_bound" stroke="#cbd5e1" strokeDasharray="4 4" dot={false} name="Lower 80%" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel title="Holdout Validation: Actual vs Predicted" subtitle="Out-of-sample backtest comparison">
          <div className="h-68">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={forecast.actual_vs_predicted}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="actual" stroke="#0f172a" strokeWidth={2} dot={false} name="Actual" />
                <Line type="monotone" dataKey="predicted" stroke="#0f766e" strokeWidth={2} dot={false} name="Predicted" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Panel>
      </div>

      <div className="grid gap-4 lg:grid-cols-12">
        <Panel title="Model Evaluation Benchmark" className="lg:col-span-6" noPadding>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                <th className="px-4 py-2">Algorithm</th>
                <th className="px-4 py-2 text-right">MAE ($)</th>
                <th className="px-4 py-2 text-right">RMSE ($)</th>
                <th className="px-4 py-2 text-right">MAPE %</th>
              </tr>
            </thead>
            <tbody>
              {forecast.model_comparison?.map((m: any) => (
                <tr key={m.model} className="border-b border-slate-100">
                  <td className="px-4 py-2.5 font-medium text-slate-900">
                    {m.model}{" "}
                    {m.model === forecast.selected_model && <StatusBadge tone="info">Selected</StatusBadge>}
                  </td>
                  <td className="px-4 py-2.5 text-right tabular-nums">${m.mae}</td>
                  <td className="px-4 py-2.5 text-right tabular-nums">${m.rmse}</td>
                  <td className="px-4 py-2.5 text-right tabular-nums">{m.mape_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>

        <Panel title="Daily Revenue Anomalies (IsolationForest + Z-Score)" className="lg:col-span-6" noPadding>
          <div className="divide-y divide-slate-100">
            {anomalies?.anomalies?.slice(0, 6).map((a: any) => (
              <div key={a.date} className="flex items-center justify-between px-4 py-2.5 text-xs">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[11px] font-semibold text-slate-900">{a.date}</span>
                    <StatusBadge tone={a.direction === "Spike" ? "success" : "danger"}>{a.direction}</StatusBadge>
                  </div>
                  <p className="mt-0.5 text-slate-600">{a.explanation}</p>
                </div>
                <span className="font-mono text-xs font-semibold tabular-nums">z={a.z_score}</span>
              </div>
            ))}
          </div>
        </Panel>
      </div>

      {backtest && backtest.status === "ready" && (
        <Panel
          title="Rolling Expanding-Window Time-Series Cross-Validation"
          subtitle={`Overall CV winner: ${backtest.best_overall_model} across ${backtest.folds.length} expanding folds (${backtest.training_days} days)`}
          noPadding
        >
          <div className="grid gap-4 border-b border-slate-200 p-4 md:grid-cols-2">
            {backtest.folds.map((f: any) => (
              <div key={f.fold} className="rounded border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
                <div className="flex items-center justify-between font-semibold text-slate-900">
                  <span>Fold #{f.fold} ({f.train_days}d train / {f.val_days}d val)</span>
                  <StatusBadge tone="info">Winner: {f.winner}</StatusBadge>
                </div>
                <p className="mt-1 font-mono text-[11px] text-slate-500">
                  Validation window: {f.val_start} → {f.val_end}
                </p>
              </div>
            ))}
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                  <th className="px-4 py-2">Model</th>
                  <th className="px-4 py-2 text-right">Folds</th>
                  <th className="px-4 py-2 text-right">Mean RMSE ($)</th>
                  <th className="px-4 py-2 text-right">Mean MAE ($)</th>
                  <th className="px-4 py-2 text-right">Mean MAPE %</th>
                </tr>
              </thead>
              <tbody>
                {backtest.model_summary.map((row: any) => (
                  <tr key={row.model} className="border-b border-slate-100">
                    <td className="px-4 py-2 font-medium text-slate-900">
                      {row.model}{" "}
                      {row.model === backtest.best_overall_model && <StatusBadge tone="success">Best CV</StatusBadge>}
                    </td>
                    <td className="px-4 py-2 text-right tabular-nums">{row.folds_evaluated}</td>
                    <td className="px-4 py-2 text-right font-semibold tabular-nums">${row.avg_rmse}</td>
                    <td className="px-4 py-2 text-right tabular-nums">${row.avg_mae}</td>
                    <td className="px-4 py-2 text-right tabular-nums">{row.avg_mape_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}
    </div>
  );
};
