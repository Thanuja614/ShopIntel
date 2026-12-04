import React from "react";
import { AlertCircle, Inbox, Loader2 } from "lucide-react";

export const LoadingState: React.FC<{ label?: string }> = ({ label = "Computing live analytics..." }) => (
  <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-white p-12 text-slate-500">
    <Loader2 className="h-6 w-6 animate-spin text-blue-600" />
    <p className="mt-3 text-sm font-medium">{label}</p>
  </div>
);

export const ErrorState: React.FC<{ message: string; onRetry?: () => void }> = ({ message, onRetry }) => (
  <div className="flex items-start justify-between gap-4 rounded-xl border border-red-200 bg-red-50 p-4 text-red-900">
    <div className="flex items-start gap-3">
      <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
      <div>
        <p className="text-sm font-semibold">Unable to load workspace data</p>
        <p className="mt-0.5 text-sm text-red-700">{message}</p>
      </div>
    </div>
    {onRetry && (
      <button
        onClick={onRetry}
        className="rounded-lg border border-red-300 bg-white px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-100"
      >
        Retry
      </button>
    )}
  </div>
);

export const EmptyState: React.FC<{ title: string; description: string }> = ({ title, description }) => (
  <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
    <Inbox className="h-8 w-8 text-slate-400" />
    <h3 className="mt-3 text-sm font-semibold text-slate-800">{title}</h3>
    <p className="mt-1 max-w-md text-xs text-slate-500">{description}</p>
  </div>
);

export const KpiCard: React.FC<{
  label: string;
  value: string;
  sublabel?: string;
  delta?: number;
}> = ({ label, value, sublabel, delta }) => (
  <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-2xs">
    <div className="flex items-center justify-between">
      <span className="text-xs font-medium tracking-wide text-slate-500 uppercase">{label}</span>
      {delta !== undefined && (
        <span
          className={`rounded-full px-2 py-0.5 text-xs font-semibold tabular-nums ${
            delta >= 0 ? "bg-emerald-50 text-emerald-700" : "bg-rose-50 text-rose-700"
          }`}
        >
          {delta >= 0 ? "+" : ""}
          {delta.toFixed(1)}%
        </span>
      )}
    </div>
    <p className="mt-2 text-2xl font-semibold tracking-tight text-slate-900 tabular-nums">{value}</p>
    {sublabel && <p className="mt-1 text-xs text-slate-500">{sublabel}</p>}
  </div>
);

