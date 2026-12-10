import { describe, expect, it } from 'vitest';
import { computeCampaignRoiPct } from './campaignRoiCalc';

describe('campaignRoiCalc', () => {
  it('computes net ROI percentage', () => {
    expect(computeCampaignRoiPct(2500, 1000)).toBe(150);
  });
});
