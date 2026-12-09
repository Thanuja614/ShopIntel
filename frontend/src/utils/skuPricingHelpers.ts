export function computePriceDeltaPct(currentPrice: number, recommendedPrice: number): number {
  if (currentPrice <= 0) return 0;
  return Number((((recommendedPrice - currentPrice) / currentPrice) * 100).toFixed(2));
}
