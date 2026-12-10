import { describe, expect, it } from 'vitest';
import { sortInsightsBySeverity } from './alertSeverityUtils';

describe('alertSeverityUtils', () => {
  it('orders critical insights first', () => {
    const sorted = sortInsightsBySeverity([
      { category: 'sales', severity: 'info', title: 'A', summary: '', recommended_action: '' },
      { category: 'stock', severity: 'critical', title: 'B', summary: '', recommended_action: '' },
    ]);
    expect(sorted[0].title).toBe('B');
  });
});
