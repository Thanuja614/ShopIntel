import React from "react";
import { Link } from "react-router-dom";
import { ArrowRight, BarChart2, CheckCircle2 } from "lucide-react";

const MODULES = [
  {
    code: "01 / REVENUE & BI",
    title: "Executive Analytics & Custom BI Workspace",
    desc: "Date-windowed revenue, gross margin, AOV, period comparisons, saved KPI views, and downloadable PDF/Excel reports.",
  },
  {
    code: "02 / CUSTOMER ML",
    title: "Purchase Prediction, Loyalty & Churn Defense",
    desc: "Quantile RFM scoring, K-Means clustering, Gradient Boosting repeat-purchase probability, and Random Forest churn scoring.",
  },
  {
    code: "03 / PRICING & MARKET",
    title: "Smart Pricing & Competitor Intelligence",
    desc: "Track competitor price indices, stockout opportunities, discount tier margins, empirical elasticity, and pricing scenarios.",
  },
  {
    code: "04 / MERCHANDISING",
    title: "Product Lifecycle, Returns & Fraud Signals",
    desc: "Introduction-to-decline SKU classification, Random Forest return rate prediction, refund analytics, and return velocity flags.",
  },
  {
    code: "05 / FORECASTING",
    title: "Multi-Model Sales & Trend Forecasting",
    desc: "Benchmarks Ridge, Random Forest, Gradient Boosting, and XGBoost on holdout splits alongside seasonal demand indices.",
  },
  {
    code: "06 / SUPPLY CHAIN",
    title: "Inventory Planning & Supplier Performance",
    desc: "Velocity-driven days-of-supply, automated restock quantities, supplier lead-time scoring, and delay risk alerts.",
  },
];

export const LandingPage: React.FC = () => {
  return (
    <div className="min-h-screen bg-[#f6f8fa] text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-6">
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 items-center justify-center rounded bg-slate-900 text-white">
              <BarChart2 className="h-4 w-4" />
            </div>
            <span className="text-sm font-semibold tracking-tight">ShopIntel</span>
            <span className="hidden rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 font-mono text-[10px] text-slate-500 sm:inline">
              Commerce Intelligence
            </span>
          </div>
          <div className="flex items-center gap-2">
            <Link
              to="/login"
              className="rounded px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              Sign in
            </Link>
            <Link
              to="/register"
              className="rounded bg-slate-900 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
            >
              Create Account
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-12 lg:py-16">
        <div className="grid gap-10 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-7">
            <p className="font-mono text-[11px] font-semibold tracking-wider text-blue-700 uppercase">
              E-Commerce Analytics · ML Forecasting · Supply &amp; Pricing
            </p>
            <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
              Operational commerce intelligence built for retail finance, merchandising, and data teams.
            </h1>
            <p className="mt-4 max-w-2xl text-sm leading-relaxed text-slate-600">
              ShopIntel connects transactional order ledgers, inventory movements, customer behavior,
              competitor pricing feeds, and scikit-learn / XGBoost models inside a unified,
              role-governed analytical workspace.
            </p>
            <div className="mt-6 flex flex-wrap items-center gap-3">
              <Link
                to="/login"
                className="inline-flex items-center gap-2 rounded bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
              >
                Open Analytics Workspace
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
              <Link
                to="/register"
                className="inline-flex items-center gap-2 rounded border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                Provision Business Tenant
              </Link>
            </div>
          </div>

          <div className="rounded-md border border-slate-200 bg-white p-5 lg:col-span-5">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <span className="text-xs font-semibold text-slate-900">Platform Architecture</span>
              <span className="font-mono text-[11px] text-emerald-700">Production-Ready Stack</span>
            </div>
            <ul className="mt-3 space-y-2.5 text-xs text-slate-600">
              {[
                "FastAPI + SQLAlchemy 2.0 + PostgreSQL / SQLite + Redis + MongoDB",
                "Scikit-learn, XGBoost, Pandas & SciPy forecasting and churn pipelines",
                "RBAC across Admin, Business Owner, Analyst, and Staff roles",
                "CSV, Excel & JSON ingestion with automated validation and versioning",
                "Exportable PDF, multi-sheet Excel, and CSV executive reports",
              ].map((item) => (
                <li key={item} className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        <section className="mt-14">
          <div className="border-b border-slate-200 pb-2.5">
            <h2 className="text-sm font-semibold text-slate-900">Integrated Analytical Modules</h2>
          </div>
          <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {MODULES.map((m) => (
              <div key={m.code} className="rounded-md border border-slate-200 bg-white p-4">
                <span className="font-mono text-[10px] font-semibold text-slate-400">{m.code}</span>
                <h3 className="mt-1.5 text-sm font-semibold text-slate-900">{m.title}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{m.desc}</p>
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
};
