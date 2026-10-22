import { describe, expect, it } from '@jest/globals';

import { defaultWindow } from '../src/lib/time';

describe('defaultWindow', () => {
  it('returns a two-hour ISO window with UTC suffixes', () => {
    const window = defaultWindow(new Date('2026-10-22T10:00:00.000Z'));

    expect(window.start_time.endsWith('Z')).toBe(true);
    expect(window.end_time.endsWith('Z')).toBe(true);
    expect(Date.parse(window.end_time) - Date.parse(window.start_time)).toBe(
      2 * 60 * 60 * 1000,
    );
  });
});
