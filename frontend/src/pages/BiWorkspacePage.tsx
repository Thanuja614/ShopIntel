import React, { useCallback, useEffect, useState } from "react";
import { Download, Trash2, Upload } from "lucide-react";
import { apiRequest, downloadProtectedFile } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";
import { ConfirmDialog, MetricStrip, PageHeader, Panel, StatusBadge, TabBar } from "../components/UiPrimitives";

export const BiWorkspacePage: React.FC = () => {
  const [tab, setTab] = useState("workspace");
  const [kpiMatrix, setKpiMatrix] = useState<any>(null);
  const [savedViews, setSavedViews] = useState<any[]>([]);
  const [selectedKpis, setSelectedKpis] = useState<string[]>([
    "total_revenue",
    "gross_margin_pct",
    "repeat_purchase_rate_pct",
    "return_rate_pct",
    "competitor_price_index",
  ]);
  const [viewName, setViewName] = useState("");
  const [daysFilter, setDaysFilter] = useState(90);
  const [deleteTarget, setDeleteTarget] = useState<{ id: number; name: string } | null>(null);

  const [datasets, setDatasets] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [quality, setQuality] = useState<any>(null);
  const [reports, setReports] = useState<any[]>([]);
  const [reportType, setReportType] = useState("executive_summary");
  const [exportFormat, setExportFormat] = useState("pdf");
  const [targetEntity, setTargetEntity] = useState("products");
  const [file, setFile] = useState<File | null>(null);
  const [statusMsg, setStatusMsg] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [kpi, views, ds, q, lg, rep] = await Promise.all([
        apiRequest(`/bi/kpi-comparison?days=${daysFilter}`),
        apiRequest<any[]>("/bi/views"),
        apiRequest<any[]>("/datasets/"),
        apiRequest("/datasets/quality"),
        apiRequest<any[]>("/datasets/logs"),
        apiRequest<any[]>("/reports/"),
      ]);
      setKpiMatrix(kpi);
      setSavedViews(views);
      setDatasets(ds);
      setQuality(q);
      setLogs(lg);
      setReports(rep);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load BI Workspace");
    } finally {
      setLoading(false);
    }
  }, [daysFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const toggleKpi = (key: string) => {
    setSelectedKpis((prev) => (prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]));
  };

  const saveCurrentView = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!viewName.trim()) return;
    await apiRequest("/bi/views", {
      method: "POST",
      body: JSON.stringify({
        name: viewName.trim(),
        module_key: "bi_workspace",
        filters: { days: daysFilter },
        kpis: selectedKpis,
      }),
    });
    setStatusMsg(`Saved BI view '${viewName.trim()}'.`);
    setViewName("");
    void load();
  };

  const confirmDeleteView = async () => {
    if (!deleteTarget) return;
    await apiRequest(`/bi/views/${deleteTarget.id}`, { method: "DELETE" });
    setStatusMsg(`Deleted view '${deleteTarget.name}'.`);
    setDeleteTarget(null);
    void load();
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    fd.append("target_entity", targetEntity);
    const res = await apiRequest<any>("/datasets/upload", { method: "POST", body: fd });
    setStatusMsg(`Imported ${res.valid_row_count}/${res.row_count} rows (Quality: ${res.quality_score}%).`);
    setFile(null);
    void load();
  };

  const handleGenerateReport = async () => {
    const res = await apiRequest<any>("/reports/generate", {
      method: "POST",
      body: JSON.stringify({ report_type: reportType, export_format: exportFormat }),
    });
    setStatusMsg(`Generated ${res.export_format.toUpperCase()} report: ${res.title}`);
    void load();
  };

  if (loading) return <LoadingState label="Loading BI Workspace, saved views, and data logs..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  const activeMetrics = (kpiMatrix?.metrics || []).filter((m: any) => selectedKpis.includes(m.key));

  return (
    <div className="space-y-5">
      <PageHeader
        title="Business Intelligence Workspace & Data Governance"
        subtitle="Custom KPI comparisons, saved views, PDF/Excel/CSV report builder, and dataset quality/processing logs."
        actions={
          <select
            value={daysFilter}
            onChange={(e) => setDaysFilter(Number(e.target.value))}
            className="rounded border border-slate-300 bg-white px-2.5 py-1 text-xs"
          >
            <option value={30}>30-Day Window</option>
            <option value={90}>90-Day Window</option>
            <option value={180}>180-Day Window</option>
          </select>
        }
      />

      {statusMsg && (
        <div className="rounded border border-blue-200 bg-blue-50 px-3 py-2 text-xs text-blue-800">{statusMsg}</div>
      )}

      {quality && (
        <MetricStrip
          items={[
            { label: "Data Quality Score", value: `${quality.overall_quality_score}%` },
            { label: "Managed Datasets", value: String(datasets.length), sublabel: `${logs.length} processing logs` },
            { label: "Saved BI Views", value: String(savedViews.length) },
            { label: "Generated Reports", value: String(reports.length) },
          ]}
        />
      )}

      <TabBar
        active={tab}
        onChange={setTab}
        tabs={[
          { key: "workspace", label: "Interactive KPI Builder & Views" },
          { key: "reports", label: "Custom Report Builder", badge: reports.length },
          { key: "data", label: "Data Management & Logs", badge: datasets.length },
        ]}
      />

      {tab === "workspace" && (
        <div className="grid gap-4 lg:grid-cols-12">
          <Panel title="Select KPIs to Compare" className="lg:col-span-4">
            <div className="space-y-1.5 text-xs">
              {(kpiMatrix?.metrics || []).map((m: any) => (
                <label key={m.key} className="flex cursor-pointer items-center justify-between rounded border border-slate-200 px-2.5 py-1.5 hover:bg-slate-50">
                  <span className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={selectedKpis.includes(m.key)}
                      onChange={() => toggleKpi(m.key)}
                    />
                    <span className="text-slate-700">{m.label}</span>
                  </span>
                  <span className="font-mono text-[11px] text-slate-500">{m.unit}</span>
                </label>
              ))}
            </div>

            <form onSubmit={saveCurrentView} className="mt-4 flex gap-2 border-t border-slate-200 pt-3">
              <input
                required
                placeholder="Save view name..."
                value={viewName}
                onChange={(e) => setViewName(e.target.value)}
                className="flex-1 rounded border border-slate-300 px-2.5 py-1 text-xs"
              />
              <button type="submit" className="rounded bg-slate-900 px-3 py-1 text-xs font-medium text-white">
                Save
              </button>
            </form>
          </Panel>

          <div className="space-y-4 lg:col-span-8">
            <Panel title="Multi-KPI Comparison Matrix" noPadding>
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                    <th className="px-4 py-2">KPI</th>
                    <th className="px-4 py-2 text-right">Current Value</th>
                    <th className="px-4 py-2 text-right">Period Delta</th>
                  </tr>
                </thead>
                <tbody>
                  {activeMetrics.map((m: any) => (
                    <tr key={m.key} className="border-b border-slate-100">
                      <td className="px-4 py-2.5 font-medium text-slate-900">{m.label}</td>
                      <td className="px-4 py-2.5 text-right font-semibold tabular-nums">
                        {m.unit === "USD" ? `$${Number(m.value).toLocaleString()}` : `${m.value} ${m.unit === "count" ? "" : m.unit}`}
                      </td>
                      <td className="px-4 py-2.5 text-right tabular-nums">
                        {m.delta_pct !== null ? `${m.delta_pct >= 0 ? "+" : ""}${m.delta_pct}%` : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Panel>

            <Panel title="Saved Analytics Views" noPadding>
              <div className="divide-y divide-slate-100">
                {savedViews.map((v) => (
                  <div key={v.id} className="flex items-center justify-between px-4 py-2.5 text-xs">
                    <div>
                      <button
                        type="button"
                        onClick={() => {
                          if (Array.isArray(v.kpis) && v.kpis.length > 0) setSelectedKpis(v.kpis);
                          if (v.filters?.days) setDaysFilter(Number(v.filters.days));
                        }}
                        className="font-semibold text-blue-700 hover:underline"
                      >
                        {v.name}
                      </button>
                      <p className="text-[11px] text-slate-500">
                        {v.kpis?.length || 0} KPIs · {v.description || "Custom saved view"}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => setDeleteTarget({ id: v.id, name: v.name })}
                      className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-700"
                      title="Delete view"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            </Panel>
          </div>
        </div>
      )}

      {tab === "reports" && (
        <div className="grid gap-4 lg:grid-cols-12">
          <Panel title="Interactive Report Builder" className="lg:col-span-5">
            <div className="space-y-3 text-xs">
              <div>
                <label className="block font-medium text-slate-700">Report Domain</label>
                <select
                  value={reportType}
                  onChange={(e) => setReportType(e.target.value)}
                  className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5"
                >
                  <option value="executive_summary">Executive Revenue &amp; KPI Summary</option>
                  <option value="customer_behavior">Customer Behavior &amp; RFM</option>
                  <option value="product_performance">Product Performance &amp; Margin</option>
                  <option value="competitor_intelligence">Competitor Intelligence &amp; Price Index</option>
                  <option value="pricing_analytics">Smart Pricing &amp; Elasticity</option>
                  <option value="returns_refunds">Returns, Refunds &amp; Risk</option>
                  <option value="inventory_planning">Inventory &amp; Restock Planning</option>
                  <option value="supplier_performance">Supplier Performance &amp; Lead Times</option>
                  <option value="sales_forecast">ML Sales Forecast</option>
                </select>
              </div>
              <div>
                <label className="block font-medium text-slate-700">Export Format</label>
                <select
                  value={exportFormat}
                  onChange={(e) => setExportFormat(e.target.value)}
                  className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5"
                >
                  <option value="pdf">PDF Document (.pdf)</option>
                  <option value="xlsx">Excel Workbook (.xlsx)</option>
                  <option value="csv">CSV Data Export (.csv)</option>
                </select>
              </div>
              <button
                type="button"
                onClick={() => void handleGenerateReport()}
                className="rounded bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-slate-800"
              >
                Generate Report
              </button>
            </div>
          </Panel>

          <Panel title="Downloadable Report Archive" className="lg:col-span-7" noPadding>
            <div className="divide-y divide-slate-100">
              {reports.map((r) => (
                <div key={r.id} className="flex items-center justify-between px-4 py-2.5 text-xs">
                  <div>
                    <p className="font-medium text-slate-900">{r.title}</p>
                    <p className="font-mono text-[11px] text-slate-500 uppercase">{r.export_format}</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => void downloadProtectedFile(r.download_url, `${r.report_type}.${r.export_format}`)}
                    className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    <Download className="h-3.5 w-3.5" />
                    Download
                  </button>
                </div>
              ))}
            </div>
          </Panel>
        </div>
      )}

      {tab === "data" && (
        <div className="space-y-4">
          <Panel title="Upload & Validate Dataset (CSV, XLSX, JSON)">
            <form onSubmit={handleUpload} className="flex flex-wrap items-center gap-3 text-xs">
              <select
                value={targetEntity}
                onChange={(e) => setTargetEntity(e.target.value)}
                className="rounded border border-slate-300 px-3 py-1.5"
              >
                <option value="products">Products Catalog</option>
                <option value="customers">Customer Profiles</option>
                <option value="competitors">Competitor Pricing Feed</option>
              </select>
              <input
                type="file"
                accept=".csv,.xlsx,.xls,.json"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
              <button
                type="submit"
                disabled={!file}
                className="inline-flex items-center gap-1.5 rounded bg-slate-900 px-3.5 py-1.5 font-semibold text-white disabled:opacity-40"
              >
                <Upload className="h-3.5 w-3.5" />
                Validate &amp; Import
              </button>
            </form>
          </Panel>

          <div className="grid gap-4 lg:grid-cols-2">
            <Panel title="Dataset Version History" noPadding>
              <div className="divide-y divide-slate-100">
                {datasets.map((d) => (
                  <div key={d.id} className="px-4 py-2.5 text-xs">
                    <div className="flex justify-between font-semibold text-slate-900">
                      <span>
                        {d.name} (v{d.version})
                      </span>
                      <StatusBadge tone={d.quality_score >= 90 ? "success" : "warning"}>
                        {d.quality_score}% Quality
                      </StatusBadge>
                    </div>
                    <p className="mt-0.5 text-[11px] text-slate-500">
                      {d.valid_row_count}/{d.row_count} valid rows · {d.duplicate_count} duplicates · {d.source_type.toUpperCase()}
                    </p>
                  </div>
                ))}
              </div>
            </Panel>

            <Panel title="Data Processing Activity Logs" noPadding>
              <div className="divide-y divide-slate-100">
                {logs.map((l) => (
                  <div key={l.id} className="flex items-center justify-between px-4 py-2.5 text-xs">
                    <div>
                      <p className="font-mono text-[11px] font-semibold text-slate-800">{l.action}</p>
                      <p className="text-[11px] text-slate-500">{l.records_processed} records processed</p>
                    </div>
                    <StatusBadge tone={l.status === "completed" ? "success" : "warning"}>{l.status}</StatusBadge>
                  </div>
                ))}
              </div>
            </Panel>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={deleteTarget !== null}
        title="Delete Saved BI View"
        description={deleteTarget ? `Remove saved view '${deleteTarget.name}' from the workspace?` : ""}
        confirmLabel="Delete View"
        tone="danger"
        onConfirm={() => void confirmDeleteView()}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
};

