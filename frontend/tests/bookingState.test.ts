import { describe, expect, it } from '@jest/globals';

import { bookingTimeLabel, isBookingStarted } from '../src/lib/bookingState';

describe('booking state', () => {
  it('detects started and future bookings', () => {
    const now = Date.parse('2026-10-23T00:00:00Z');
    expect(isBookingStarted('2026-10-22T23:00:00Z', now)).toBe(true);
    expect(isBookingStarted('2026-10-23T01:00:00Z', now)).toBe(false);
  });

  it('labels started bookings by status', () => {
    expect(bookingTimeLabel('confirmed', true)).toBe('Started');
    expect(bookingTimeLabel('completed', true)).toBe('Past');
    expect(bookingTimeLabel('confirmed', false)).toBeNull();
  });
});
