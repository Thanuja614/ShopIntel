import { describe, expect, it } from 'vitest';
import { computeGrossMarginPct } from './marginCalculator';

describe('marginCalculator', () => {
  it('computes gross margin and guards zero price', () => {
    expect(computeGrossMarginPct(100, 60)).toBe(40);
    expect(computeGrossMarginPct(0, 10)).toBe(0);
  });
});
