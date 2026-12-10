import { describe, expect, it } from 'vitest';
import { classifyChurnProbability } from './churnRiskUtils';

describe('churnRiskUtils', () => {
  it('maps probabilities into risk tiers', () => {
    expect(classifyChurnProbability(0.85)).toBe('critical');
    expect(classifyChurnProbability(0.1)).toBe('low');
  });
});
