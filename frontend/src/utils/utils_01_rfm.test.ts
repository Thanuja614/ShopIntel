import { describe, expect, it } from 'vitest';
import { getRfmSegmentTone } from './rfmSegmentUtils';

describe('rfmSegmentUtils', () => {
  it('maps Champions and At Risk to distinct tones', () => {
    expect(getRfmSegmentTone('Champions')).toBe('emerald');
    expect(getRfmSegmentTone('At Risk')).toBe('amber');
  });
});
