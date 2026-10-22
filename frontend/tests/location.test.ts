import { describe, expect, it } from '@jest/globals';

import { resolveSearchOrigin } from '../src/lib/location';

describe('resolveSearchOrigin', () => {
  it('uses the device position when permission is granted', () => {
    expect(
      resolveSearchOrigin({
        permission: 'granted',
        position: { lat: 12.3, lng: 45.6 },
      }),
    ).toEqual({ source: 'device', lat: 12.3, lng: 45.6 });
  });

  it('falls back to manual coordinates without a device position', () => {
    expect(
      resolveSearchOrigin({
        permission: 'granted',
        position: null,
        manual: { lat: 12.3, lng: 45.6 },
      }),
    ).toEqual({ source: 'manual', lat: 12.3, lng: 45.6 });
  });

  it('uses manual coordinates when permission is denied', () => {
    expect(
      resolveSearchOrigin({
        permission: 'denied',
        manual: { lat: -12.3, lng: 100.2 },
      }),
    ).toEqual({ source: 'manual', lat: -12.3, lng: 100.2 });
  });

  it('returns none when permission is denied without manual coordinates', () => {
    expect(resolveSearchOrigin({ permission: 'denied' })).toEqual({
      source: 'none',
    });
  });

  it('rejects invalid manual coordinates', () => {
    expect(
      resolveSearchOrigin({
        permission: 'denied',
        manual: { lat: 91, lng: 45.6 },
      }),
    ).toEqual({ source: 'none' });
  });
});
