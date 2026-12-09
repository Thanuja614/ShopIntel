export type RfmSegment = 'Champions' | 'Loyal Customers' | 'New / Promising' | 'At Risk' | 'Hibernating' | 'Potential Loyalists';

export const RFM_SEGMENT_TONES: Record<RfmSegment, string> = {
  Champions: 'emerald',
  'Loyal Customers': 'blue',
  'New / Promising': 'cyan',
  'At Risk': 'amber',
  Hibernating: 'rose',
  'Potential Loyalists': 'indigo',
};

export function getRfmSegmentTone(segment: RfmSegment): string {
  return RFM_SEGMENT_TONES[segment];
}
