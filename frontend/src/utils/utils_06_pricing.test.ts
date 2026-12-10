import { describe, expect, it } from 'vitest';
import { computePriceDeltaPct } from './skuPricingHelpers';

describe('skuPricingHelpers', () => {
  it('computes positive and negative recommendation deltas', () => {
    expect(computePriceDeltaPct(100, 115)).toBe(15);
    expect(computePriceDeltaPct(0, 50)).toBe(0);
  });
});
