import React, { useCallback, useEffect, useState } from "react";
import { Download, Upload } from "lucide-react";
import { apiRequest, downloadProtectedFile } from "../api/client";
import { ErrorState, KpiCard, LoadingState } from "../components/DataState";
import { useAuth } from "../context/AuthContext";

export const ReportsDatasetsPage: React.FC = () => {
  const [datasets, setDatasets] = useState<any[]>([]);
  const [quality, setQuality] = useState<any>(null);
  const [reports, setReports] = useState<any[]>([]);
  const [reportType, setReportType] = useState("executive_summary");
  const [exportFormat, setExportFormat] = useState("pdf");
  const [targetEntity, setTargetEntity] = useState("products");
  const [file, setFile] = useState<File | null>(null);
  const [statusMsg, setStatusMsg] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    const [ds, q, rep] = await Promise.all([
      apiRequest<any[]>("/datasets/"),
      apiRequest("/datasets/quality"),
      apiRequest<any[]>("/reports/"),
    ]);
    setDatasets(ds);
    setQuality(q);
    setReports(rep);
    setLoading(false);
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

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
    setStatusMsg(`Generated report: ${res.title} (${res.export_format.toUpperCase()}).`);
    void load();
  };

  if (loading) return <LoadingState label="Loading dataset quality monitor and BI reports..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Datasets, Data Quality &amp; BI Reports</h1>
        <p className="mt-1 text-sm text-slate-500">
          Upload CSV/Excel/JSON datasets, audit data integrity, and export PDF, Excel, or CSV reports.
        </p>
      </div>

      {statusMsg && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-2 text-xs text-blue-800">{statusMsg}</div>
      )}

      {quality && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <KpiCard label="Data Quality Score" value={`${quality.overall_quality_score}%`} />
          <KpiCard label="Catalog SKUs" value={String(quality.total_products)} />
          <KpiCard label="Customer Profiles" value={String(quality.total_customers)} />
          <KpiCard
            label="Synthetic Records"
            value={`${quality.synthetic_records.products} SKUs / ${quality.synthetic_records.customers} Cust`}
            sublabel="Explicitly labeled synthetic"
          />
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={handleUpload} className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
          <div className="flex items-center gap-2">
            <Upload className="h-4 w-4 text-blue-600" />
            <h2 className="text-sm font-semibold text-slate-900">Import Dataset (CSV, XLSX, JSON)</h2>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <select
              value={targetEntity}
              onChange={(e) => setTargetEntity(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            >
              <option value="products">Products Catalog</option>
              <option value="customers">Customer Profiles</option>
            </select>
            <input
              type="file"
              accept=".csv,.xlsx,.xls,.json"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="text-xs"
            />
          </div>
          <button
            type="submit"
            disabled={!file}
            className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white disabled:opacity-50"
          >
            Validate &amp; Import Dataset
          </button>
        </form>

        <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
          <h2 className="text-sm font-semibold text-slate-900">Generate Downloadable BI Report</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <select
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            >
              <option value="executive_summary">Executive Revenue Summary</option>
              <option value="customer_behavior">Customer Behavior &amp; RFM</option>
              <option value="product_performance">Product Performance</option>
              <option value="inventory_planning">Inventory Planning</option>
              <option value="sales_forecast">ML Sales Forecast</option>
            </select>
            <select
              value={exportFormat}
              onChange={(e) => setExportFormat(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            >
              <option value="pdf">PDF Document (.pdf)</option>
              <option value="xlsx">Excel Workbook (.xlsx)</option>
              <option value="csv">CSV Table (.csv)</option>
            </select>
          </div>
          <button
            onClick={() => void handleGenerateReport()}
            className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white"
          >
            Generate Report
          </button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Dataset Import &amp; Version History</h2>
          <div className="mt-3 space-y-2.5 text-xs">
            {datasets.map((d) => (
              <div key={d.id} className="rounded-lg border border-slate-200 p-3">
                <div className="flex justify-between font-semibold text-slate-900">
                  <span>
                    {d.name} (v{d.version})
                  </span>
                  <span>Quality {d.quality_score}%</span>
                </div>
                <p className="mt-1 text-slate-500">
                  {d.valid_row_count}/{d.row_count} valid rows · {d.source_type.toUpperCase()}
                  {d.is_synthetic && " · Synthetic Benchmark"}
                </p>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Generated Reports Archive</h2>
          <div className="mt-3 space-y-2.5 text-xs">
            {reports.map((r) => (
              <div key={r.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-3">
                <div>
                  <p className="font-semibold text-slate-900">{r.title}</p>
                  <p className="text-slate-500">{r.export_format.toUpperCase()}</p>
                </div>
                <button
                  onClick={() => void downloadProtectedFile(r.download_url, `${r.report_type}.${r.export_format}`)}
                  className="inline-flex items-center gap-1.5 rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <Download className="h-3.5 w-3.5" />
                  Download
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export const AdminPage: React.FC = () => {
  const [overview, setOverview] = useState<any>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      apiRequest("/admin/overview"),
      apiRequest<any[]>("/admin/users"),
      apiRequest<any[]>("/admin/audit-logs?limit=20"),
    ])
      .then(([ov, us, lg]) => {
        setOverview(ov);
        setUsers(us);
        setLogs(lg);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Admin access required"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState label="Loading admin telemetry and RBAC controls..." />;
  if (error) return <ErrorState message={error} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Admin Control &amp; System Health</h1>
        <p className="mt-1 text-sm text-slate-500">
          RBAC user governance, infrastructure status, and immutable security audit logs.
        </p>
      </div>

      {overview && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <KpiCard
            label="System Health"
            value={overview.system_health.status.toUpperCase()}
            sublabel={`Cache: ${overview.system_health.cache_backend} · Docs: ${overview.system_health.document_store_backend}`}
          />
          <KpiCard label="Platform Users" value={String(overview.counts.users)} />
          <KpiCard label="Business Tenants" value={String(overview.counts.businesses)} />
          <KpiCard label="Unread Alerts" value={String(overview.counts.unread_notifications)} />
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">User Directory &amp; Roles</h2>
          <table className="mt-3 w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2">Name</th>
                <th className="py-2">Email</th>
                <th className="py-2">Role</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className="border-b border-slate-100">
                  <td className="py-2 font-medium text-slate-900">{u.full_name}</td>
                  <td className="py-2 text-slate-600">{u.email}</td>
                  <td className="py-2 capitalize">{u.role.replace("_", " ")}</td>
                  <td className="py-2">{u.is_active ? "Active" : "Disabled"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Recent Security Audit Trail</h2>
          <div className="mt-3 space-y-2 text-xs">
            {logs.map((l) => (
              <div key={l.id} className="flex justify-between border-b border-slate-100 pb-1.5">
                <span className="font-mono text-slate-800">{l.action}</span>
                <span className="text-slate-500">
                  {l.resource_type} #{l.resource_id || "-"}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export const ProfilePage: React.FC = () => {
  const { user, refreshProfile } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [jobTitle, setJobTitle] = useState(user?.job_title || "");
  const [history, setHistory] = useState<any[]>([]);
  const [savedMsg, setSavedMsg] = useState("");

  useEffect(() => {
    apiRequest<any[]>("/auth/login-history").then(setHistory).catch(() => {});
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/auth/me", {
      method: "PATCH",
      body: JSON.stringify({ full_name: fullName, job_title: jobTitle }),
    });
    await refreshProfile();
    setSavedMsg("Profile updated.");
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold tracking-tight text-slate-900">Profile &amp; Session Security</h1>
      {savedMsg && <div className="rounded-lg bg-emerald-50 p-3 text-xs text-emerald-700">{savedMsg}</div>}
      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={save} className="rounded-xl border border-slate-200 bg-white p-5 space-y-4 text-xs">
          <h2 className="text-sm font-semibold text-slate-900">Account Details</h2>
          <div>
            <label className="block font-medium text-slate-700">Full Name</label>
            <input
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block font-medium text-slate-700">Job Title</label>
            <input
              value={jobTitle}
              onChange={(e) => setJobTitle(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <button className="rounded-lg bg-blue-600 px-4 py-2 font-semibold text-white">Save Profile</button>
        </form>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Recent Login Activity</h2>
          <div className="mt-3 space-y-2 text-xs">
            {history.slice(0, 10).map((h) => (
              <div key={h.id} className="flex justify-between border-b border-slate-100 pb-1.5">
                <span>{h.email_attempted}</span>
                <span className={h.success ? "text-emerald-700" : "text-rose-700"}>
                  {h.success ? "Success" : h.failure_reason || "Failed"}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

