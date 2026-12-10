import { describe, expect, it } from 'vitest';
import { computeChannelRoas } from './channelAttributionUtils';

describe('channelAttributionUtils', () => {
  it('calculates ROAS ratio safely', () => {
    expect(computeChannelRoas(5000, 1000)).toBe(5);
    expect(computeChannelRoas(500, 0)).toBe(0);
  });
});
