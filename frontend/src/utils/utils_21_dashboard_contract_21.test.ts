import { describe, expect, it } from 'vitest';
import type { DashboardResponse } from '../types';

describe('DashboardResponse contract #21', () => {
  it('validates KPI structure', () => {
    const resp: DashboardResponse = { kpis: { total_revenue: 2100, total_orders: 21, total_customers: 21, total_products: 10, average_order_value: 100, revenue_growth_pct: 5.5, gross_margin_pct: 32.0 }, monthly_sales: [], yearly_sales: [], channel_breakdown: [], customer_acquisition: [] };
    expect(resp.kpis.total_orders).toBe(21);
  });
});
