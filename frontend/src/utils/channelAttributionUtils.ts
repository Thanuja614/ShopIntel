export function computeChannelRoas(revenue: number, spend: number): number {
  if (spend <= 0) return 0;
  return Number((revenue / spend).toFixed(2));
}
