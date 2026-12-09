export function computeReorderPoint(dailyDemand: number, leadTimeDays: number, safetyStock = 0): number {
  return Math.ceil(Math.max(0, dailyDemand) * Math.max(0, leadTimeDays) + Math.max(0, safetyStock));
}
