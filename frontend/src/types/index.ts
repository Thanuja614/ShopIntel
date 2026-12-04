export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  role: "admin" | "business_owner" | "analyst" | "staff";
  business_id: number | null;
  business_name: string | null;
  job_title: string | null;
  phone: string | null;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
}

export interface TokenPayload {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: UserProfile;
}

export interface DashboardResponse {
  kpis: {
    total_revenue: number;
    total_orders: number;
    total_customers: number;
    total_products: number;
    average_order_value: number;
    revenue_growth_pct: number;
    gross_margin_pct: number;
  };
  monthly_sales: Array<{ month: string; revenue: number; orders: number; avg_order_value: number }>;
  yearly_sales: Array<{ year: string; revenue: number; orders: number }>;
  channel_breakdown: Array<{ channel: string; revenue: number; orders: number }>;
  customer_acquisition: Array<{ channel: string; customers: number }>;
}

export interface AutomatedInsight {
  category: string;
  severity: "positive" | "warning" | "critical" | "info";
  title: string;
  summary: string;
  recommended_action: string;
}

