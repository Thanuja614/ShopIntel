import { describe, expect, it } from 'vitest';
import { getRetentionOpacity } from './cohortRetentionUtils';

describe('cohortRetentionUtils', () => {
  it('clamps opacity between 0.1 and 1', () => {
    expect(getRetentionOpacity(0)).toBe(0.1);
    expect(getRetentionOpacity(80)).toBe(0.8);
  });
});
