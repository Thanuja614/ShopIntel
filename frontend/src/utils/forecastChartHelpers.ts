export function computeForecastSpread(upper: number, lower: number): number {
  return Number(Math.max(0, upper - lower).toFixed(2));
}
