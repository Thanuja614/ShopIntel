import { describe, expect, it } from 'vitest';
import { escapeCsvField } from './csvExportHelpers';

describe('csvExportHelpers', () => {
  it('escapes commas and quotes', () => {
    expect(escapeCsvField('SKU,1')).toBe('"SKU,1"');
  });
});
