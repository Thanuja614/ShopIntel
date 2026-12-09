export function computeGrossMarginPct(price: number, cost: number): number {
  if (price <= 0) return 0;
  return Number((((price - cost) / price) * 100).toFixed(2));
}
