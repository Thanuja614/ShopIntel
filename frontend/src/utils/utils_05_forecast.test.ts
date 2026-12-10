import { describe, expect, it } from 'vitest';
import { computeForecastSpread } from './forecastChartHelpers';

describe('forecastChartHelpers', () => {
  it('computes non-negative spread', () => {
    expect(computeForecastSpread(150.5, 100.25)).toBe(50.25);
    expect(computeForecastSpread(80, 100)).toBe(0);
  });
});
