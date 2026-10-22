import { beforeEach, describe, expect, it, jest } from '@jest/globals';

import { searchNearby } from '../src/lib/discovery';
import { buildQuery } from '../src/lib/query';

const mockApiFetch = jest.fn<(path: string) => Promise<unknown>>();

jest.mock('../src/lib/api', () => ({
  ApiError: class ApiError extends Error {
    status: number;
    detail: string;

    constructor(status: number, detail: string) {
      super(detail);
      this.status = status;
      this.detail = detail;
    }
  },
  apiFetch: (path: string) => mockApiFetch(path),
}));

describe('buildQuery', () => {
  it('skips empty values and encodes special characters', () => {
    expect(
      buildQuery({
        keep: 'hello world & more',
        empty: '',
        absent: undefined,
        none: null,
      }),
    ).toBe('?keep=hello+world+%26+more');
  });
});

describe('searchNearby', () => {
  beforeEach(() => {
    mockApiFetch.mockReset();
    mockApiFetch.mockResolvedValue({ results: [], excluded_count: 0 });
  });

  it('rejects invalid latitude without calling fetch', async () => {
    await expect(
      searchNearby({
        lat: 91,
        lng: 10,
        start_time: '2026-10-22T10:00:00Z',
        end_time: '2026-10-22T12:00:00Z',
      }),
    ).rejects.toMatchObject({ status: 422 });
    expect(mockApiFetch).not.toHaveBeenCalled();
  });

  it('rejects a naive timestamp without calling fetch', async () => {
    await expect(
      searchNearby({
        lat: 10,
        lng: 10,
        start_time: '2026-10-22T10:00:00',
        end_time: '2026-10-22T12:00:00Z',
      }),
    ).rejects.toMatchObject({ status: 422 });
    expect(mockApiFetch).not.toHaveBeenCalled();
  });

  it('rejects an end time that is not after the start time', async () => {
    await expect(
      searchNearby({
        lat: 10,
        lng: 10,
        start_time: '2026-10-22T12:00:00Z',
        end_time: '2026-10-22T10:00:00Z',
      }),
    ).rejects.toMatchObject({ status: 422 });
    expect(mockApiFetch).not.toHaveBeenCalled();
  });

  it('sends the expected encoded query string for a valid request', async () => {
    const params = {
      lat: 10,
      lng: 20,
      radius_km: 7,
      connector_type: 'ccs2' as const,
      min_power_kw: 11,
      max_price: 25,
      start_time: '2026-10-22T10:00:00+05:30',
      end_time: '2026-10-22T12:00:00+05:30',
      include_excluded: true,
    };

    await searchNearby(params);

    expect(mockApiFetch).toHaveBeenCalledWith(
      '/chargers/nearby?lat=10&lng=20&radius_km=7&connector_type=ccs2&min_power_kw=11&max_price=25&start_time=2026-10-22T10%3A00%3A00%2B05%3A30&end_time=2026-10-22T12%3A00%3A00%2B05%3A30&include_excluded=true',
    );
  });
});
