import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { BarChart2, ShieldCheck } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("owner@shopintel.io");
  const [password, setPassword] = useState("Owner123!");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
      navigate("/app/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid min-h-screen bg-[#f6f8fa] lg:grid-cols-12">
      <div className="hidden flex-col justify-between border-r border-slate-200 bg-slate-900 p-10 text-slate-100 lg:col-span-5 lg:flex">
        <div className="flex items-center gap-2">
          <div className="flex h-7 w-7 items-center justify-center rounded bg-white text-slate-900">
            <BarChart2 className="h-4 w-4" />
          </div>
          <span className="text-sm font-semibold">ShopIntel</span>
        </div>
        <div>
          <p className="font-mono text-[11px] text-blue-300 uppercase">Enterprise Commerce BI</p>
          <h2 className="mt-2 text-2xl font-semibold tracking-tight text-white">
            Unified revenue telemetry, pricing intelligence, and predictive retention.
          </h2>
          <p className="mt-3 text-xs leading-relaxed text-slate-400">
            Authenticated sessions are protected with bcrypt password hashing, JWT rotation,
            role-based access control, and full audit logging.
          </p>
        </div>
        <div className="flex items-center gap-2 text-[11px] text-slate-400">
          <ShieldCheck className="h-4 w-4 text-emerald-400" />
          <span>Role-governed access · Demo workspace uses labeled synthetic data</span>
        </div>
      </div>

      <div className="flex items-center justify-center p-6 lg:col-span-7">
        <div className="w-full max-w-sm rounded-md border border-slate-200 bg-white p-6">
          <h1 className="text-base font-semibold text-slate-900">Sign in to ShopIntel</h1>
          <p className="mt-0.5 text-xs text-slate-500">Enter your workspace credentials to continue.</p>

          {error && (
            <div className="mt-3 rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-5 space-y-3.5">
            <div>
              <label className="block text-xs font-medium text-slate-700">Work Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded bg-slate-900 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
            >
              {submitting ? "Authenticating..." : "Sign in"}
            </button>
          </form>

          <div className="mt-4 border-t border-slate-200 pt-3">
            <p className="text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
              Development Demo Credentials
            </p>
            <div className="mt-2 grid grid-cols-2 gap-1.5 text-[11px]">
              {[
                ["Admin", "admin@shopintel.io", "Admin123!"],
                ["Business Owner", "owner@shopintel.io", "Owner123!"],
                ["Analyst", "analyst@shopintel.io", "Analyst123!"],
                ["Staff", "staff@shopintel.io", "Staff123!"],
              ].map(([label, em, pw]) => (
                <button
                  key={label}
                  type="button"
                  onClick={() => {
                    setEmail(em);
                    setPassword(pw);
                  }}
                  className="rounded border border-slate-200 bg-slate-50 px-2 py-1 text-left font-medium text-slate-700 hover:bg-slate-100"
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-4 flex items-center justify-between text-xs text-slate-600">
            <Link to="/forgot-password" className="text-blue-600 hover:underline">
              Forgot password?
            </Link>
            <Link to="/register" className="text-blue-600 hover:underline">
              Create account
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [businessName, setBusinessName] = useState("");
  const [role, setRole] = useState("business_owner");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await register({ full_name: fullName, email, password, role, business_name: businessName });
      navigate("/app/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#f6f8fa] px-4">
      <div className="w-full max-w-md rounded-md border border-slate-200 bg-white p-6">
        <h1 className="text-base font-semibold text-slate-900">Create ShopIntel Account</h1>
        <p className="mt-0.5 text-xs text-slate-500">Provision a business tenant and analytics workspace.</p>

        {error && (
          <div className="mt-3 rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-4 space-y-3">
          <div>
            <label className="block text-xs font-medium text-slate-700">Full Name</label>
            <input
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700">Work Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700">Business Name</label>
            <input
              required
              value={businessName}
              onChange={(e) => setBusinessName(e.target.value)}
              className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700">Role</label>
            <select
              value={role}
              onChange={(e) => setRole(e.target.value)}
              className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
            >
              <option value="business_owner">Business Owner</option>
              <option value="analyst">Analyst</option>
              <option value="staff">Operations Staff</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700">Password (min 8 characters)</label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded bg-slate-900 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
          >
            {submitting ? "Provisioning workspace..." : "Create Account"}
          </button>
        </form>

        <p className="mt-4 text-center text-xs text-slate-600">
          Already registered?{" "}
          <Link to="/login" className="text-blue-600 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
};

export const ForgotPasswordPage: React.FC = () => {
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState("");
  const [step, setStep] = useState<"request" | "reset">("request");

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiRequest<{ message: string; detail?: string }>("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
    if (res.detail?.includes("reset_token=")) {
      setToken(res.detail.split("reset_token=")[1]);
    }
    setMessage(res.message);
    setStep("reset");
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiRequest<{ message: string }>("/auth/reset-password", {
      method: "POST",
      body: JSON.stringify({ token, new_password: newPassword }),
    });
    setMessage(res.message);
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#f6f8fa] px-4">
      <div className="w-full max-w-sm rounded-md border border-slate-200 bg-white p-6">
        <h1 className="text-base font-semibold text-slate-900">Password Recovery</h1>
        {message && (
          <div className="mt-3 rounded border border-blue-200 bg-blue-50 px-3 py-2 text-xs text-blue-800">
            {message}
          </div>
        )}
        {step === "request" ? (
          <form onSubmit={handleRequest} className="mt-4 space-y-3">
            <div>
              <label className="block text-xs font-medium text-slate-700">Account Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
            <button className="w-full rounded bg-slate-900 py-2 text-xs font-semibold text-white">
              Generate Reset Token
            </button>
          </form>
        ) : (
          <form onSubmit={handleReset} className="mt-4 space-y-3">
            <div>
              <label className="block text-xs font-medium text-slate-700">Reset Token</label>
              <input
                required
                value={token}
                onChange={(e) => setToken(e.target.value)}
                className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 font-mono text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">New Password</label>
              <input
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="mt-1 w-full rounded border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
            <button className="w-full rounded bg-slate-900 py-2 text-xs font-semibold text-white">
              Reset Password
            </button>
          </form>
        )}
        <p className="mt-4 text-center text-xs">
          <Link to="/login" className="text-blue-600 hover:underline">
            Back to Sign in
          </Link>
        </p>
      </div>
    </div>
  );
};
