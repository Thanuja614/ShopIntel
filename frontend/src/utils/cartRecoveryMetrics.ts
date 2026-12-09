export function computeRecoveryRatePct(recovered: number, abandoned: number): number {
  if (abandoned <= 0) return 0;
  return Number(((recovered / abandoned) * 100).toFixed(1));
}
