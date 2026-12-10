import React, { useCallback, useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { ErrorState, LoadingState } from "../components/DataState";
import { ConfirmDialog, MetricStrip, PageHeader, Panel, StatusBadge } from "../components/UiPrimitives";
import { useAuth } from "../context/AuthContext";

export { BiWorkspacePage as ReportsDatasetsPage } from "./BiWorkspacePage";

export const AdminPage: React.FC = () => {
  const [overview, setOverview] = useState<any>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [auditSummary, setAuditSummary] = useState<any>(null);
  const [actionFilter, setActionFilter] = useState("");
  const [resourceFilter, setResourceFilter] = useState("");
  const [loginActs, setLoginActs] = useState<any[]>([]);
  const [confirmUser, setConfirmUser] = useState<{ id: number; name: string; nextActive: boolean } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const qs = new URLSearchParams({ limit: "30" });
      if (actionFilter.trim()) qs.set("action", actionFilter.trim());
      if (resourceFilter) qs.set("resource_type", resourceFilter);

      const [ov, us, lg, lgSum, la] = await Promise.all([
        apiRequest("/admin/overview"),
        apiRequest<any[]>("/admin/users"),
        apiRequest<any[]>(`/admin/audit-logs?${qs.toString()}`),
        apiRequest("/admin/audit-logs/summary").catch(() => null),
        apiRequest<any[]>("/admin/login-activities?limit=15"),
      ]);
      setOverview(ov);
      setUsers(us);
      setLogs(lg);
      setAuditSummary(lgSum);
      setLoginActs(la);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Admin access required");
    } finally {
      setLoading(false);
    }
  }, [actionFilter, resourceFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const toggleUserStatus = async () => {
    if (!confirmUser) return;
    await apiRequest(`/admin/users/${confirmUser.id}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: confirmUser.nextActive }),
    });
    setConfirmUser(null);
    void load();
  };

  if (loading) return <LoadingState label="Loading admin telemetry and RBAC controls..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Admin Control & System Health"
        subtitle="RBAC user governance, infrastructure diagnostics, authentication history, and audit trails."
      />

      {overview && (
        <MetricStrip
          items={[
            {
              label: "System Status",
              value: overview.system_health.status.toUpperCase(),
              sublabel: `Cache: ${overview.system_health.cache_backend} · Docs: ${overview.system_health.document_store_backend}`,
            },
            { label: "Platform Users", value: String(overview.counts.users) },
            { label: "Business Tenants", value: String(overview.counts.businesses) },
            { label: "Unread Alerts", value: String(overview.counts.unread_notifications) },
          ]}
        />
      )}

      <div className="grid gap-4 lg:grid-cols-12">
        <Panel title="User Directory & RBAC Access" className="lg:col-span-7" noPadding>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
                <th className="px-4 py-2">Name</th>
                <th className="px-4 py-2">Email</th>
                <th className="px-4 py-2">Role</th>
                <th className="px-4 py-2">Status</th>
                <th className="px-4 py-2">Control</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className="border-b border-slate-100">
                  <td className="px-4 py-2 font-medium text-slate-900">{u.full_name}</td>
                  <td className="px-4 py-2 text-slate-600">{u.email}</td>
                  <td className="px-4 py-2 capitalize">{u.role.replace("_", " ")}</td>
                  <td className="px-4 py-2">
                    <StatusBadge tone={u.is_active ? "success" : "danger"}>
                      {u.is_active ? "Active" : "Disabled"}
                    </StatusBadge>
                  </td>
                  <td className="px-4 py-2">
                    <button
                      type="button"
                      onClick={() => setConfirmUser({ id: u.id, name: u.full_name, nextActive: !u.is_active })}
                      className="text-blue-600 hover:underline"
                    >
                      {u.is_active ? "Disable" : "Enable"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>

        <Panel
          title="Security Audit Trail"
          subtitle={auditSummary ? `${auditSummary.total_events} total immutable events logged` : undefined}
          className="lg:col-span-5"
          actions={
            <div className="flex items-center gap-1.5">
              <select
                value={resourceFilter}
                onChange={(e) => setResourceFilter(e.target.value)}
                className="rounded border border-slate-300 bg-white px-2 py-1 text-[11px]"
              >
                <option value="">All Resources</option>
                {(auditSummary?.by_resource_type || []).map((r: any) => (
                  <option key={r.resource_type} value={r.resource_type}>
                    {r.resource_type} ({r.count})
                  </option>
                ))}
              </select>
              <input
                type="search"
                placeholder="Action filter..."
                value={actionFilter}
                onChange={(e) => setActionFilter(e.target.value)}
                className="w-28 rounded border border-slate-300 bg-white px-2 py-1 text-[11px]"
              />
            </div>
          }
          noPadding
        >
          <div className="max-h-72 divide-y divide-slate-100 overflow-y-auto">
            {logs.length === 0 ? (
              <p className="px-4 py-4 text-xs text-slate-500">No audit events match the selected filters.</p>
            ) : (
              logs.slice(0, 15).map((l) => (
                <div key={l.id} className="flex justify-between px-4 py-2 text-xs">
                  <span className="font-mono text-[11px] text-slate-800">{l.action}</span>
                  <span className="text-slate-500">
                    {l.resource_type} #{l.resource_id || "-"}
                  </span>
                </div>
              ))
            )}
          </div>
        </Panel>
      </div>

      <Panel title="Global Login Activity" noPadding>
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-medium text-slate-500">
              <th className="px-4 py-2">Email</th>
              <th className="px-4 py-2">Outcome</th>
              <th className="px-4 py-2">Reason</th>
              <th className="px-4 py-2">Timestamp</th>
            </tr>
          </thead>
          <tbody>
            {loginActs.map((a) => (
              <tr key={a.id} className="border-b border-slate-100">
                <td className="px-4 py-2 text-slate-900">{a.email_attempted}</td>
                <td className="px-4 py-2">
                  <StatusBadge tone={a.success ? "success" : "danger"}>{a.success ? "Success" : "Failed"}</StatusBadge>
                </td>
                <td className="px-4 py-2 text-slate-500">{a.failure_reason || "—"}</td>
                <td className="px-4 py-2 font-mono text-[11px] text-slate-500">{a.created_at}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>

      <ConfirmDialog
        open={confirmUser !== null}
        title="Confirm User Access Change"
        description={
          confirmUser
            ? `${confirmUser.nextActive ? "Re-enable" : "Disable"} account access for ${confirmUser.name}?`
            : ""
        }
        confirmLabel={confirmUser?.nextActive ? "Enable Account" : "Disable Account"}
        tone={confirmUser?.nextActive ? "primary" : "danger"}
        onConfirm={() => void toggleUserStatus()}
        onCancel={() => setConfirmUser(null)}
      />
    </div>
  );
};

export const ProfilePage: React.FC = () => {
  const { user, refreshProfile } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [jobTitle, setJobTitle] = useState(user?.job_title || "");
  const [phone, setPhone] = useState(user?.phone || "");
  const [history, setHistory] = useState<any[]>([]);
  const [sessions, setSessions] = useState<any[]>([]);
  const [savedMsg, setSavedMsg] = useState("");

  useEffect(() => {
    Promise.all([
      apiRequest<any[]>("/auth/login-history"),
      apiRequest<any[]>("/auth/sessions"),
    ])
      .then(([h, s]) => {
        setHistory(h);
        setSessions(s);
      })
      .catch(() => {});
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/auth/me", {
      method: "PATCH",
      body: JSON.stringify({ full_name: fullName, job_title: jobTitle, phone }),
    });
    await refreshProfile();
    setSavedMsg("Profile settings updated.");
  };

  return (
    <div className="space-y-5">
      <PageHeader title="User Settings & Session Security" subtitle="Manage account profile, active sessions, and login history." />
      {savedMsg && <div className="rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-700">{savedMsg}</div>}
      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Profile Details">
          <form onSubmit={save} className="space-y-3 text-xs">
            <div>
              <label className="block font-medium text-slate-700">Full Name</label>
              <input
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-700">Job Title</label>
              <input
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
                className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-700">Phone</label>
              <input
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
            <button className="rounded bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-slate-800">
              Save Changes
            </button>
          </form>
        </Panel>

        <Panel title="Recent Login Activity & Active Sessions" noPadding>
          <div className="divide-y divide-slate-100">
            {history.slice(0, 8).map((h) => (
              <div key={h.id} className="flex items-center justify-between px-4 py-2 text-xs">
                <span>{h.email_attempted}</span>
                <StatusBadge tone={h.success ? "success" : "danger"}>
                  {h.success ? "Success" : h.failure_reason || "Failed"}
                </StatusBadge>
              </div>
            ))}
          </div>
          <div className="border-t border-slate-200 px-4 py-2 text-[11px] text-slate-500">
            Tracked sessions: {sessions.length}
          </div>
        </Panel>
      </div>
    </div>
  );
};
