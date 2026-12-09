import type { AutomatedInsight } from '../types';

const WEIGHT: Record<AutomatedInsight['severity'], number> = {
  critical: 4,
  warning: 3,
  positive: 2,
  info: 1,
};

export function sortInsightsBySeverity(items: AutomatedInsight[]): AutomatedInsight[] {
  return [...items].sort((a, b) => WEIGHT[b.severity] - WEIGHT[a.severity]);
}
