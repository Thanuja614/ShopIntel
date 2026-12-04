import React from "react";
import { AlertCircle, Inbox, Loader2 } from "lucide-react";

export const LoadingState: React.FC<{ label?: string }> = ({ label = "Loading analytical view..." }) => (
  <div className="flex flex-col items-center justify-center rounded-md border border-slate-200 bg-white p-10 text-slate-500">
    <Loader2 className="h-5 w-5 animate-spin text-blue-600" />
    <p className="mt-2.5 text-xs font-medium">{label}</p>
  </div>
);

export const ErrorState: React.FC<{ message: string; onRetry?: () => void }> = ({ message, onRetry }) => (
  <div className="flex items-start justify-between gap-4 rounded-md border border-rose-200 bg-rose-50 px-4 py-3 text-rose-900">
    <div className="flex items-start gap-2.5">
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
      <div>
        <p className="text-xs font-semibold">Unable to load workspace data</p>
        <p className="mt-0.5 text-xs text-rose-700">{message}</p>
      </div>
    </div>
    {onRetry && (
      <button
        type="button"
        onClick={onRetry}
        className="rounded border border-rose-300 bg-white px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-100"
      >
        Retry
      </button>
    )}
  </div>
);

export const EmptyState: React.FC<{ title: string; description: string }> = ({ title, description }) => (
  <div className="flex flex-col items-center justify-center rounded-md border border-dashed border-slate-300 bg-white p-8 text-center">
    <Inbox className="h-6 w-6 text-slate-400" />
    <h3 className="mt-2.5 text-xs font-semibold text-slate-800">{title}</h3>
    <p className="mt-1 max-w-md text-xs text-slate-500">{description}</p>
  </div>
);

export const KpiCard: React.FC<{
  label: string;
  value: string;
  sublabel?: string;
  delta?: number;
}> = ({ label, value, sublabel, delta }) => (
  <div className="rounded-md border border-slate-200 bg-white px-4 py-3.5">
    <div className="flex items-center justify-between gap-2">
      <span className="text-[11px] font-medium tracking-wider text-slate-500 uppercase">{label}</span>
      {delta !== undefined && (
        <span
          className={`rounded px-1.5 py-0.5 text-[11px] font-medium tabular-nums ${
            delta >= 0 ? "bg-emerald-50 text-emerald-700" : "bg-rose-50 text-rose-700"
          }`}
        >
          {delta >= 0 ? "+" : ""}
          {delta.toFixed(1)}%
        </span>
      )}
    </div>
    <p className="mt-1.5 text-xl font-semibold tracking-tight text-slate-900 tabular-nums">{value}</p>
    {sublabel && <p className="mt-0.5 text-[11px] text-slate-500">{sublabel}</p>}
  </div>
);
