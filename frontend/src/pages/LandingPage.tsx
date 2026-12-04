import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  Boxes,
  BrainCircuit,
  LineChart,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";

const CAPABILITIES = [
  {
    icon: LineChart,
    title: "Multi-Model Sales Forecasting",
    desc: "Automated model selection across Ridge, Random Forest, Gradient Boosting, and XGBoost with MAE/RMSE/MAPE evaluation.",
  },
  {
    icon: TrendingUp,
    title: "Emerging Trend Detection",
    desc: "Detects surging SKUs, seasonal demand indices, and category momentum before stockouts occur.",
  },
  {
    icon: BrainCircuit,
    title: "RFM & Churn Intelligence",
    desc: "Combines quantile RFM scoring, K-Means clustering, and Random Forest churn risk scoring.",
  },
  {
    icon: Sparkles,
    title: "Association & Recommendations",
    desc: "Apriori basket mining (support, confidence, lift) paired with item-based collaborative filtering.",
  },
  {
    icon: Boxes,
    title: "Intelligent Inventory Planning",
    desc: "Velocity-driven days-of-supply tracking, overstock detection, and automated restock quantities.",
  },
  {
    icon: ShieldCheck,
    title: "Enterprise Governance & BI Exports",
    desc: "Role-based access control, dataset quality auditing, audit trails, and downloadable PDF/Excel/CSV reports.",
  },
];

export const LandingPage: React.FC = () => {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-white">
              <BarChart3 className="h-4.5 w-4.5" />
            </div>
            <span className="text-base font-bold tracking-tight">ShopIntel</span>
          </div>
          <div className="flex items-center gap-3">
            <Link
              to="/login"
              className="rounded-lg px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
            >
              Sign in
            </Link>
            <Link
              to="/register"
              className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
            >
              Get Started
            </Link>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-7xl px-6 py-16 lg:py-22">
        <div className="max-w-3xl">
          <span className="inline-flex items-center rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-700 ring-1 ring-blue-200">
            Enterprise E-Commerce Analytics &amp; ML Forecasting
          </span>
          <h1 className="mt-5 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
            Turn transactional commerce data into predictive revenue intelligence.
          </h1>
          <p className="mt-5 text-lg leading-relaxed text-slate-600">
            ShopIntel unifies order telemetry, customer behavioral segmentation, inventory velocity,
            cart funnel diagnostics, and scikit-learn / XGBoost forecasting into one operational platform.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-4">
            <Link
              to="/login"
              className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-5 py-3 text-sm font-semibold text-white hover:bg-slate-800"
            >
              Launch Workspace
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/register"
              className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-100"
            >
              Create Business Account
            </Link>
          </div>
        </div>

        <div className="mt-16 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {CAPABILITIES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="rounded-xl border border-slate-200 bg-white p-6">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-slate-100 text-blue-600">
                <Icon className="h-5 w-5" />
              </div>
              <h2 className="mt-4 text-base font-semibold text-slate-900">{title}</h2>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{desc}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};

