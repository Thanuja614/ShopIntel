export function computeCampaignRoiPct(attributedRevenue: number, cost: number): number {
  if (cost <= 0) return 0;
  return Number((((attributedRevenue - cost) / cost) * 100).toFixed(1));
}
