import { describe, expect, it } from 'vitest';
import { computeTotalPages } from './paginationUtils';

describe('paginationUtils', () => {
  it('returns at least 1 page', () => {
    expect(computeTotalPages(0, 25)).toBe(1);
    expect(computeTotalPages(51, 25)).toBe(3);
  });
});
