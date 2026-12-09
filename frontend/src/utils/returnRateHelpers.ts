export function isHighReturnRate(returnedQty: number, soldQty: number, threshold = 0.15): boolean {
  if (soldQty <= 0) return false;
  return returnedQty / soldQty >= threshold;
}
