import { describe, expect, it } from 'vitest';
import { computeReorderPoint } from './supplierLeadTimeUtils';

describe('supplierLeadTimeUtils', () => {
  it('computes rounded reorder point with safety stock', () => {
    expect(computeReorderPoint(4.2, 5, 10)).toBe(31);
  });
});
