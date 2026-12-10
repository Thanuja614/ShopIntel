import React, { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart2,
  Bell,
  Boxes,
  Compass,
  Cpu,
  FileSpreadsheet,
  LayoutDashboard,
  Lightbulb,
  LineChart,
  LogOut,
  Megaphone,
  Menu,
  Package,
  Receipt,
  Scale,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  UserCircle,
  Users,
  X,
} from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

interface NavGroup {
  heading: string;
  items: Array<{ to: string; label: string; icon: React.FC<{ className?: string }> }>;
}

const NAV_GROUPS: NavGroup[] = [
  {
    heading: "Executive",
    items: [
      { to: "/app/dashboard", label: "Overview", icon: LayoutDashboard },
      { to: "/app/insights", label: "Business Insights", icon: Lightbulb },
    ],
  },
  {
    heading: "Customers & Growth",
    items: [
      { to: "/app/customers", label: "Customer & Retention", icon: Users },
      { to: "/app/marketing", label: "Marketing Intelligence", icon: Megaphone },
    ],
  },
  {
    heading: "Merchandising",
    items: [
      { to: "/app/products", label: "Products, PLM & Returns", icon: Package },
      { to: "/app/pricing", label: "Pricing & Competitors", icon: Scale },
    ],
  },
  {
    heading: "Forecasting & ML",
    items: [
      { to: "/app/forecasting", label: "Sales Forecasting", icon: LineChart },
      { to: "/app/trends", label: "Trend Prediction", icon: TrendingUp },
      { to: "/app/recommendations", label: "Recommendations", icon: Sparkles },
      { to: "/app/ml-lab", label: "ML Lab & Cohorts", icon: Cpu },
    ],
  },
  {
    heading: "Operations & BI",
    items: [
      { to: "/app/orders", label: "Orders & Payments", icon: Receipt },
      { to: "/app/inventory", label: "Inventory & Suppliers", icon: Boxes },
      { to: "/app/bi", label: "BI Workspace & Data", icon: FileSpreadsheet },
      { to: "/app/automation", label: "Automation & Alerts", icon: Activity },
    ],
  },
];

export const AppLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<any[]>([]);

  const loadNotifications = () => {
    apiRequest<any[]>("/admin/notifications?unread_only=true")
      .then(setNotifications)
      .catch(() => {});
  };

  useEffect(() => {
    loadNotifications();
  }, [location.pathname]);

  const markRead = async (id: number) => {
    await apiRequest(`/admin/notifications/${id}/read`, { method: "POST" });
    setNotifications((prev) => prev.filter((n) => n.id !== id));
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const canAccessAdmin = user?.role === "admin" || user?.role === "business_owner";

  return (
    <div className="flex min-h-screen bg-[#f6f8fa] text-slate-900">
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Compact Commercial Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-60 flex-col border-r border-slate-200 bg-white lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-12 items-center justify-between border-b border-slate-200 px-4">
          <div className="flex items-center gap-2">
            <div className="flex h-6.5 w-6.5 items-center justify-center rounded bg-slate-900 text-white">
              <BarChart2 className="h-3.5 w-3.5" />
            </div>
            <span className="text-sm font-semibold tracking-tight text-slate-900">ShopIntel</span>
            <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-medium text-slate-600">
              v2.0
            </span>
          </div>
          <button
            type="button"
            aria-label="Close navigation"
            className="lg:hidden"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="h-4 w-4 text-slate-500" />
          </button>
        </div>

        <nav className="flex-1 space-y-4 overflow-y-auto px-2.5 py-3" aria-label="Main navigation">
          {NAV_GROUPS.map((group) => (
            <div key={group.heading}>
              <p className="px-2.5 pb-1 text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
                {group.heading}
              </p>
              <div className="space-y-0.5">
                {group.items.map(({ to, label, icon: Icon }) => (
                  <NavLink
                    key={to}
                    to={to}
                    onClick={() => setSidebarOpen(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-2.5 rounded px-2.5 py-1.5 text-[13px] font-medium transition-colors ${
                        isActive
                          ? "bg-slate-900 text-white"
                          : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                      }`
                    }
                  >
                    <Icon className="h-3.5 w-3.5 shrink-0" />
                    <span className="truncate">{label}</span>
                  </NavLink>
                ))}
              </div>
            </div>
          ))}

          <div>
            <p className="px-2.5 pb-1 text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
              Governance
            </p>
            <div className="space-y-0.5">
              {canAccessAdmin && (
                <NavLink
                  to="/app/admin"
                  onClick={() => setSidebarOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-2.5 rounded px-2.5 py-1.5 text-[13px] font-medium transition-colors ${
                      isActive
                        ? "bg-slate-900 text-white"
                        : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                    }`
                  }
                >
                  <ShieldCheck className="h-3.5 w-3.5 shrink-0" />
                  <span>Admin Control</span>
                </NavLink>
              )}
              <NavLink
                to="/app/profile"
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 rounded px-2.5 py-1.5 text-[13px] font-medium transition-colors ${
                    isActive
                      ? "bg-slate-900 text-white"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  }`
                }
              >
                <UserCircle className="h-3.5 w-3.5 shrink-0" />
                <span>User Settings</span>
              </NavLink>
            </div>
          </div>
        </nav>

        <div className="border-t border-slate-200 p-3">
          <div className="flex items-center justify-between gap-2">
            <div className="min-w-0">
              <p className="truncate text-xs font-semibold text-slate-900">{user?.full_name}</p>
              <p className="truncate text-[11px] text-slate-500 capitalize">
                {user?.role.replace("_", " ")}
              </p>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              title="Sign out"
              className="rounded border border-slate-200 p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
            >
              <LogOut className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Workspace */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-12 items-center justify-between border-b border-slate-200 bg-white px-4 lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              aria-label="Open navigation"
              onClick={() => setSidebarOpen(true)}
              className="rounded p-1 text-slate-600 hover:bg-slate-100 lg:hidden"
            >
              <Menu className="h-4.5 w-4.5" />
            </button>
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Compass className="h-3.5 w-3.5 text-slate-400" />
              <span className="font-medium text-slate-800">{user?.business_name || "ShopIntel Workspace"}</span>
              <span className="hidden text-slate-300 sm:inline">/</span>
              <span className="hidden rounded border border-amber-200 bg-amber-50 px-1.5 py-0.5 text-[10px] font-medium text-amber-800 sm:inline">
                Synthetic Benchmark Data Active
              </span>
            </div>
          </div>

          <div className="relative flex items-center gap-3">
            <button
              type="button"
              onClick={() => setNotifOpen((o) => !o)}
              className="relative rounded border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50"
              aria-label="Alerts"
            >
              <Bell className="h-3.5 w-3.5" />
              {notifications.length > 0 && (
                <span className="absolute -top-1 -right-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-rose-600 px-1 text-[10px] font-bold text-white tabular-nums">
                  {notifications.length}
                </span>
              )}
            </button>

            {notifOpen && (
              <div className="absolute top-10 right-0 z-50 w-80 rounded-md border border-slate-200 bg-white p-3 shadow-lg">
                <div className="flex items-center justify-between border-b border-slate-200 pb-2">
                  <span className="text-xs font-semibold text-slate-900">Active Alerts</span>
                  <button
                    type="button"
                    onClick={() => setNotifOpen(false)}
                    className="text-[11px] text-slate-500 hover:text-slate-900"
                  >
                    Close
                  </button>
                </div>
                <div className="mt-2 max-h-64 space-y-2 overflow-y-auto">
                  {notifications.length === 0 ? (
                    <p className="py-4 text-center text-xs text-slate-500">No unread alerts.</p>
                  ) : (
                    notifications.map((n) => (
                      <div key={n.id} className="rounded border border-slate-200 bg-slate-50 p-2 text-xs">
                        <p className="font-semibold text-slate-900">{n.title}</p>
                        <p className="mt-0.5 text-[11px] text-slate-600">{n.message}</p>
                        <button
                          type="button"
                          onClick={() => void markRead(n.id)}
                          className="mt-1 text-[11px] font-medium text-blue-600 hover:underline"
                        >
                          Acknowledge
                        </button>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}

            <span className="hidden text-xs text-slate-500 md:inline">{user?.email}</span>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1440px] flex-1 p-4 lg:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
