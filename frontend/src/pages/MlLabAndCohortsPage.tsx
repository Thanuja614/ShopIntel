import React, { useCallback, useEffect, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiRequest } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";
import { ConfirmDialog, MetricStrip, PageHeader, Panel, StatusBadge, TabBar } from "../components/UiPrimitives";

export const MlLabAndCohortsPage: React.FC = () => {
  const [tab, setTab] = useState("registry");
  const [registry, setRegistry] = useState<any>(null);
  const [cohorts, setCohorts] = useState<any>(null);
  const [confirmRetrain, setConfirmRetrain] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [reg, coh] = await Promise.all([
        apiRequest("/intelligence/model-registry"),
        apiRequest("/analytics/cohorts?max_months=7"),
      ]);
      setRegistry(reg);
      setCohorts(coh);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load ML registry & cohorts");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const executeRetrain = async () => {
    setConfirmRetrain(false);
    const res = await apiRequest<any>("/intelligence/retrain", { method: "POST" });
    setRegistry(res);
    setStatusMsg(`Retrained ${res.total_models} ML models cleanly (cleared ${res.cache_keys_cleared} cache keys).`);
  };

  if (loading) return <LoadingState label="Evaluating ML models and monthly retention cohorts..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!registry || !cohorts) return null;

  return (
    <div className="space-y-5">
      <PageHeader
        title="ML Model Evaluation Lab & Cohort Retention"
        subtitle="Real out-of-sample model benchmarks, feature importances, retraining triggers, and monthly buyer retention cohorts."
        actions={
          <button
            type="button"
            onClick={() => setConfirmRetrain(true)}
            className="rounded bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
          >
            Retrain All Models
          </button>
        }
      />

      {statusMsg && (
        <div className="rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
          {statusMsg}
        </div>
      )}

      <MetricStrip
        items={[
          { label: "Active ML Models", value: String(registry.total_models), sublabel: "All evaluated on live SQL data" },
          { label: "Tracked Cohorts", value: String(cohorts.summary.total_cohorts), sublabel: "Monthly acquisition cohorts" },
          { label: "Avg M1 Retention", value: `${cohorts.summary.avg_m1_retention_pct}%`, sublabel: "Month-1 repeat rate" },
          { label: "Avg M3 Retention", value: `${cohorts.summary.avg_m3_retention_pct}%`, sublabel: "Month-3 repeat rate" },
        ]}
      />

      <TabBar
        active={tab}
        onChange={setTab}
        tabs={[
          { key: "registry", label: "ML Model Registry", badge: registry.total_models },
          { key: "cohorts", label: "Cohort Retention Matrix", badge: cohorts.summary.total_cohorts },
        ]}
      />

      {tab === "registry" && (
        <div className="grid gap-4 lg:grid-cols-2">
          {registry.models.map((m: any) => (
            <Panel
              key={m.model_key}
              title={m.display_name}
              subtitle={`${m.algorithm} · ${m.task}`}
              actions={<StatusBadge tone={m.status === "ready" ? "success" : "warning"}>{m.status}</StatusBadge>}
            >
              <div className="flex items-baseline justify-between border-b border-slate-100 pb-3">
                <div>
                  <span className="text-[11px] text-slate-500 uppercase">{m.primary_metric_name}</span>
                  <p className="text-xl font-semibold text-slate-900 tabular-nums">{m.primary_metric_value}</p>
                </div>
                <span className="text-xs font-medium text-slate-600">{m.secondary_metric}</span>
              </div>

              {m.feature_importances && (
                <div className="mt-3 space-y-1.5 text-xs">
                  <p className="font-medium text-slate-700">Feature Importances</p>
                  {Object.entries(m.feature_importances).map(([feat, imp]: [string, any]) => (
                    <div key={feat} className="flex items-center justify-between">
                      <span className="font-mono text-[11px] text-slate-600">{feat}</span>
                      <span className="font-semibold tabular-nums">{(Number(imp) * 100).toFixed(1)}%</span>
                    </div>
                  ))}
                </div>
              )}

              {m.candidates && (
                <div className="mt-3 space-y-1 text-xs">
                  <p className="font-medium text-slate-700">Candidate Benchmark (RMSE)</p>
                  {m.candidates.map((c: any) => (
                    <div key={c.model} className="flex justify-between text-slate-600">
                      <span>{c.model}</span>
                      <span className="tabular-nums">${c.rmse} (MAPE {c.mape_pct}%)</span>
                    </div>
                  ))}
                </div>
              )}
            </Panel>
          ))}
        </div>
      )}

      {tab === "cohorts" && (
        <div className="space-y-4">
          <Panel title="Average Cohort Retention Curve (%)">
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={cohorts.average_retention_curve}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="month_label" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="avg_retention_pct" stroke="#1d4ed8" strokeWidth={2} name="Retention %" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </Panel>

          <Panel title="Monthly Acquisition Cohort Retention Matrix" noPadding>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                    <th className="px-4 py-2">Cohort</th>
                    <th className="px-4 py-2 text-right">Size</th>
                    {["M0", "M1", "M2", "M3", "M4", "M5", "M6"].map((m) => (
                      <th key={m} className="px-3 py-2 text-right">{m}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {cohorts.cohorts.map((row: any) => (
                    <tr key={row.cohort} className="border-b border-slate-100">
                      <td className="px-4 py-2 font-mono text-[11px] font-medium text-slate-900">{row.cohort}</td>
                      <td className="px-4 py-2 text-right tabular-nums">{row.cohort_size}</td>
                      {[0, 1, 2, 3, 4, 5, 6].map((idx) => {
                        const cell = row.periods.find((p: any) => p.month_offset === idx);
                        return (
                          <td key={idx} className="px-3 py-2 text-right tabular-nums">
                            {cell ? (
                              <span
                                className={`inline-block rounded px-1.5 py-0.5 text-[11px] font-medium ${
                                  cell.retention_pct >= 50
                                    ? "bg-blue-100 text-blue-800"
                                    : cell.retention_pct >= 25
                                      ? "bg-blue-50 text-blue-700"
                                      : "bg-slate-100 text-slate-600"
                                }`}
                              >
                                {cell.retention_pct}%
                              </span>
                            ) : (
                              "—"
                            )}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}

      <ConfirmDialog
        open={confirmRetrain}
        title="Retrain All Production ML Models"
        description="Invalidate cached predictions and retrain Sales Forecasting, Churn, Repeat Purchase, and Return Rate models on latest records?"
        confirmLabel="Retrain Models"
        onConfirm={() => void executeRetrain()}
        onCancel={() => setConfirmRetrain(false)}
      />
    </div>
  );
};
