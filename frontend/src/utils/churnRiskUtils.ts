export type ChurnRiskTier = 'low' | 'medium' | 'high' | 'critical';

export function classifyChurnProbability(prob: number): ChurnRiskTier {
  if (prob >= 0.75) return 'critical';
  if (prob >= 0.5) return 'high';
  if (prob >= 0.25) return 'medium';
  return 'low';
}
