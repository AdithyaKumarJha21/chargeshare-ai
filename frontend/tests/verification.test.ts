import { describe, expect, it } from '@jest/globals';

import { VERIFICATION_NOTE, verificationLabel } from '../src/lib/verification';

describe('verification labels', () => {
  it.each([
    ['self_reported', 'Host-reported'],
    ['under_review', 'Under review'],
    ['verified', 'Checked by ChargeShare (listing details only)'],
    ['other', 'Unknown status'],
  ])('maps %s', (status, label) => {
    expect(verificationLabel(status)).toBe(label);
  });

  it('uses the safety disclaimer', () => {
    expect(VERIFICATION_NOTE).toBe(
      'This is not an electrical safety check or certification.',
    );
  });
});
