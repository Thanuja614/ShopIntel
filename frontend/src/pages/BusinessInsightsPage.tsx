import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight } from "lucide-react";
import { apiRequest } from "../api/client";
import { EmptyState, ErrorState, LoadingState } from "../components/DataState";
import { PageHeader, Panel, StatusBadge, TabBar } from "../components/UiPrimitives";

const DOMAIN_ROUTES: Record<string, string> = {
  sales: "/app/forecasting",
  trends: "/app/trends",
  customers: "/app/customers",
  inventory: "/app/inventory",
  returns: "/app/products",
  pricing: "/app/pricing",
};

export const BusinessInsightsPage: React.FC = () => {
  const [insights, setInsights] = useState<any[]>([]);
  const [domain, setDomain] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const rows = await apiRequest<any[]>("/intelligence/insights");
      setInsights(rows);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to compute automated insights");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  if (loading) return <LoadingState label="Synthesizing evidence-backed insights across all modules..." />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  const filtered = insights.filter((i) => domain === "all" || (i.domain || "sales") === domain);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Advanced Business Insights"
        subtitle="Every insight below is derived directly from transactional SQL aggregates, ML predictions, and statistical anomaly detection."
        actions={
          <button
            type="button"
            onClick={() => void load()}
            className="rounded border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Recompute Insights
          </button>
        }
      />

      <TabBar
        active={domain}
        onChange={setDomain}
        tabs={[
          { key: "all", label: "All Insights", badge: insights.length },
          { key: "sales", label: "Sales & Funnel" },
          { key: "customers", label: "Customer Retention" },
          { key: "trends", label: "Demand Trends" },
          { key: "inventory", label: "Inventory Risk" },
          { key: "returns", label: "Returns & Refunds" },
          { key: "pricing", label: "Competitive Pricing" },
        ]}
      />

      {filtered.length === 0 ? (
        <EmptyState
          title="No alerts in this domain"
          description="No material threshold breaches or anomalies were detected for the selected analytical domain."
        />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {filtered.map((item, idx) => (
            <Panel key={idx}>
              <div className="flex items-start justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <StatusBadge
                      tone={
                        item.severity === "critical"
                          ? "danger"
                          : item.severity === "warning"
                            ? "warning"
                            : item.severity === "positive"
                              ? "success"
                              : "info"
                      }
                    >
                      {item.category}
                    </StatusBadge>
                    <span className="font-mono text-[11px] text-slate-400 uppercase">{item.domain}</span>
                  </div>
                  <h3 className="text-sm font-semibold text-slate-900">{item.title}</h3>
                </div>
                {item.metric_value && (
                  <div className="rounded border border-slate-200 bg-slate-50 px-2.5 py-1 text-right">
                    <span className="block text-[10px] text-slate-500">{item.metric_label}</span>
                    <span className="text-sm font-semibold text-slate-900 tabular-nums">{item.metric_value}</span>
                  </div>
                )}
              </div>

              <p className="mt-2.5 text-xs leading-relaxed text-slate-600">{item.summary}</p>

              <div className="mt-3 flex items-center justify-between gap-3 border-t border-slate-100 pt-2.5 text-xs">
                <span className="font-medium text-slate-800">Action: {item.recommended_action}</span>
                <Link
                  to={DOMAIN_ROUTES[item.domain] || "/app/dashboard"}
                  className="inline-flex shrink-0 items-center gap-1 font-medium text-blue-600 hover:underline"
                >
                  Inspect
                  <ArrowUpRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </Panel>
          ))}
        </div>
      )}
    </div>
  );
};

