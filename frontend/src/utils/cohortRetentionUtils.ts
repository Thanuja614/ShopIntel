export function getRetentionOpacity(retentionPct: number): number {
  return Number(Math.min(1, Math.max(0.1, retentionPct / 100)).toFixed(2));
}
