import React, { useCallback, useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";
import { ConfirmDialog, MetricStrip, PageHeader, Panel, StatusBadge, TabBar } from "../components/UiPrimitives";

interface RuleDefinition {
  rule_key: string;
  name: string;
  metric: string;
  operator: string;
  default_threshold: number;
  severity: string;
  category: string;
}

interface RuleResult {
  rule_key: string;
  name: string;
  observed_value: number;
  threshold: number;
  severity: string;
  triggered: boolean;
}

interface SnapshotRow {
  id: number;
  period_label: string;
  payload: {
    kpis?: {
      total_revenue?: number;
      total_orders?: number;
      average_order_value?: number;
      total_customers?: number;
    };
    alerts_triggered?: number;
  };
  computed_at: string;
}

export const AutomationPage: React.FC = () => {
  const [tab, setTab] = useState("rules");
  const [definitions, setDefinitions] = useState<RuleDefinition[]>([]);
  const [liveStatus, setLiveStatus] = useState<{ rules_evaluated: number; triggered_count: number; results: RuleResult[] } | null>(null);
  const [snapshots, setSnapshots] = useState<SnapshotRow[]>([]);
  const [thresholds, setThresholds] = useState<Record<string, string>>({});
  const [confirmRun, setConfirmRun] = useState(false);
  const [running, setRunning] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [rulesRes, snapsRes] = await Promise.all([
        apiRequest<{ definitions: RuleDefinition[]; live_status: any }>("/automation/rules"),
        apiRequest<SnapshotRow[]>("/automation/snapshots"),
      ]);
      setDefinitions(rulesRes.definitions);
      setLiveStatus(rulesRes.live_status);
      setSnapshots(snapsRes);
      setThresholds((prev) => {
        const next: Record<string, string> = { ...prev };
        for (const def of rulesRes.definitions) {
          if (next[def.rule_key] === undefined) {
            next[def.rule_key] = String(def.default_threshold);
          }
        }
        return next;
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load automation rules & snapshots");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const executeRun = async () => {
    setConfirmRun(false);
    setRunning(true);
    setError("");
    try {
      const numericThresholds: Record<string, number> = {};
      for (const def of definitions) {
        const parsed = Number(thresholds[def.rule_key]);
        numericThresholds[def.rule_key] = Number.isFinite(parsed) ? parsed : def.default_threshold;
      }
      const res = await apiRequest<any>("/automation/run", {
        method: "POST",
        body: JSON.stringify({ thresholds: numericThresholds }),
      });
      setLiveStatus(res.alerts);
      setStatusMsg(
        `Snapshot #${res.snapshot_id} persisted (${res.period_label}) — ${res.alerts.triggered_count} of ${res.alerts.rules_evaluated} rules triggered.`,
      );
      const updatedSnapshots = await apiRequest<SnapshotRow[]>("/automation/snapshots");
      setSnapshots(updatedSnapshots);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to execute automation cycle");
    } finally {
      setRunning(false);
    }
  };

  if (loading) return <LoadingState label="Evaluating automated threshold rules and snapshot ledger..." />;
  if (error && !liveStatus) return <ErrorState message={error} onRetry={load} />;
  if (!liveStatus) return null;

  const resultMap = new Map<string, RuleResult>(liveStatus.results.map((r) => [r.rule_key, r]));

  return (
    <div className="space-y-5">
      <PageHeader
        title="Automation & Alert Rules"
        subtitle="Configure operational threshold rules across inventory, churn, returns, and cart abandonment, and persist scheduled KPI snapshots."
        actions={
          <button
            type="button"
            disabled={running}
            onClick={() => setConfirmRun(true)}
            className="rounded bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
          >
            {running ? "Running Cycle..." : "Run Snapshot & Alerts"}
          </button>
        }
      />

      {error && (
        <div className="rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">{error}</div>
      )}

      {statusMsg && (
        <div className="rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
          {statusMsg}
        </div>
      )}

      <MetricStrip
        items={[
          { label: "Configured Rules", value: String(definitions.length), sublabel: "Threshold monitors" },
          {
            label: "Active Breaches",
            value: String(liveStatus.triggered_count),
            sublabel: `${liveStatus.rules_evaluated} rules evaluated live`,
          },
          { label: "Saved Snapshots", value: String(snapshots.length), sublabel: "Persisted KPI checkpoints" },
          {
            label: "Last Snapshot",
            value: snapshots[0] ? snapshots[0].period_label : "None yet",
            sublabel: snapshots[0] ? `${snapshots[0].payload.alerts_triggered ?? 0} alerts on run` : "Run a cycle to record",
          },
        ]}
      />

      <TabBar
        active={tab}
        onChange={setTab}
        tabs={[
          { key: "rules", label: "Threshold Rules", badge: definitions.length },
          { key: "snapshots", label: "Execution Snapshots", badge: snapshots.length },
        ]}
      />

      {tab === "rules" && (
        <Panel
          title="Operational Threshold Monitors"
          subtitle="Adjust rule thresholds below and trigger an automation cycle to evaluate live KPIs and emit persistent notifications."
        >
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
                  <th className="py-2 pr-3">Rule</th>
                  <th className="py-2 pr-3">Metric</th>
                  <th className="py-2 pr-3 text-right">Observed</th>
                  <th className="py-2 pr-3 text-right">Condition</th>
                  <th className="py-2 pr-3">Threshold</th>
                  <th className="py-2 pr-3">Severity</th>
                  <th className="py-2 text-right">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {definitions.map((def) => {
                  const res = resultMap.get(def.rule_key);
                  const tone = def.severity === "critical" ? "danger" : def.severity === "warning" ? "warning" : "info";
                  return (
                    <tr key={def.rule_key} className="hover:bg-slate-50">
                      <td className="py-2.5 pr-3">
                        <div className="font-medium text-slate-900">{def.name}</div>
                        <div className="font-mono text-[11px] text-slate-500">{def.rule_key}</div>
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-[11px] text-slate-600">{def.metric}</td>
                      <td className="py-2.5 pr-3 text-right font-semibold tabular-nums text-slate-900">
                        {res ? res.observed_value : "—"}
                      </td>
                      <td className="py-2.5 pr-3 text-right font-mono text-slate-600">{def.operator}</td>
                      <td className="py-2.5 pr-3">
                        <input
                          type="number"
                          step="0.1"
                          aria-label={`${def.name} threshold`}
                          value={thresholds[def.rule_key] ?? String(def.default_threshold)}
                          onChange={(e) =>
                            setThresholds((prev) => ({
                              ...prev,
                              [def.rule_key]: e.target.value,
                            }))
                          }
                          className="w-24 rounded border border-slate-300 bg-white px-2 py-1 text-right text-xs tabular-nums"
                        />
                      </td>
                      <td className="py-2.5 pr-3">
                        <StatusBadge tone={tone}>{def.severity}</StatusBadge>
                      </td>
                      <td className="py-2.5 text-right">
                        <StatusBadge tone={res?.triggered ? "danger" : "success"}>
                          {res?.triggered ? "TRIGGERED" : "OK"}
                        </StatusBadge>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      {tab === "snapshots" && (
        <Panel
          title="Scheduled Executive KPI Snapshots"
          subtitle="Historical snapshots written by the automation scheduler into AnalyticsResult and DataProcessingLog."
        >
          {snapshots.length === 0 ? (
            <p className="py-6 text-center text-xs text-slate-500">
              No automation snapshots have been recorded yet. Click &ldquo;Run Snapshot &amp; Alerts&rdquo; to create one.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
                    <th className="py-2 pr-3">ID</th>
                    <th className="py-2 pr-3">Period Label</th>
                    <th className="py-2 pr-3 text-right">Revenue</th>
                    <th className="py-2 pr-3 text-right">Orders</th>
                    <th className="py-2 pr-3 text-right">AOV</th>
                    <th className="py-2 pr-3 text-right">Alerts</th>
                    <th className="py-2 text-right">Recorded At</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {snapshots.map((snap) => (
                    <tr key={snap.id} className="hover:bg-slate-50">
                      <td className="py-2.5 pr-3 font-mono text-slate-600">#{snap.id}</td>
                      <td className="py-2.5 pr-3 font-medium text-slate-900">{snap.period_label}</td>
                      <td className="py-2.5 pr-3 text-right tabular-nums text-slate-800">
                        ${Number(snap.payload.kpis?.total_revenue ?? 0).toLocaleString()}
                      </td>
                      <td className="py-2.5 pr-3 text-right tabular-nums text-slate-800">
                        {Number(snap.payload.kpis?.total_orders ?? 0).toLocaleString()}
                      </td>
                      <td className="py-2.5 pr-3 text-right tabular-nums text-slate-800">
                        ${Number(snap.payload.kpis?.average_order_value ?? 0).toFixed(2)}
                      </td>
                      <td className="py-2.5 pr-3 text-right">
                        <StatusBadge tone={(snap.payload.alerts_triggered ?? 0) > 0 ? "warning" : "success"}>
                          {snap.payload.alerts_triggered ?? 0}
                        </StatusBadge>
                      </td>
                      <td className="py-2.5 text-right text-slate-500">
                        {new Date(snap.computed_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
      )}

      <ConfirmDialog
        open={confirmRun}
        title="Run Automation Snapshot & Alert Evaluation"
        description="Evaluate all operational threshold rules with your configured cutoffs, emit notifications for breached rules, and store a new executive KPI snapshot?"
        confirmLabel="Execute Cycle"
        onConfirm={() => void executeRun()}
        onCancel={() => setConfirmRun(false)}
      />
    </div>
  );
};
