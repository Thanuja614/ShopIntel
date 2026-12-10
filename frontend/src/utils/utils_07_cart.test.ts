import { describe, expect, it } from 'vitest';
import { computeRecoveryRatePct } from './cartRecoveryMetrics';

describe('cartRecoveryMetrics', () => {
  it('computes recovery rate cleanly', () => {
    expect(computeRecoveryRatePct(15, 60)).toBe(25);
    expect(computeRecoveryRatePct(0, 0)).toBe(0);
  });
});
