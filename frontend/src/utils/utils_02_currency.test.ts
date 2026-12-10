import { describe, expect, it } from 'vitest';
import { formatGrowthDelta, formatRevenueUsd } from './currencyFormatters';

describe('currencyFormatters', () => {
  it('formats USD and signed deltas', () => {
    expect(formatRevenueUsd(1250)).toContain('1,250');
    expect(formatGrowthDelta(4.5)).toBe('+4.5%');
  });
});
