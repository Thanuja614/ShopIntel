import { describe, expect, it } from 'vitest';
import { isHighReturnRate } from './returnRateHelpers';

describe('returnRateHelpers', () => {
  it('flags return rates above threshold', () => {
    expect(isHighReturnRate(20, 100)).toBe(true);
    expect(isHighReturnRate(5, 100)).toBe(false);
  });
});
