import { beforeEach, describe, expect, it, jest } from '@jest/globals';

const mockApiFetch = jest.fn<(path: string, options?: RequestInit) => Promise<unknown>>();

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
  apiFetch: (path: string, options?: RequestInit) => mockApiFetch(path, options),
}));

import { createReview } from '../src/lib/reviews';

describe('review helper', () => {
  beforeEach(() => {
    mockApiFetch.mockReset();
    mockApiFetch.mockResolvedValue({});
  });

  it('rejects an invalid rating before fetch', async () => {
    await expect(createReview('booking-id', { rating: 6 }))
      .rejects.toMatchObject({ status: 422 });
    expect(mockApiFetch).not.toHaveBeenCalled();
  });

  it('sends the exact valid review body', async () => {
    await createReview('booking-id', { rating: 5, comment: 'Great access.' });
    expect(mockApiFetch).toHaveBeenCalledWith('/bookings/booking-id/review', {
      method: 'POST',
      body: JSON.stringify({ rating: 5, comment: 'Great access.' }),
    });
  });
});
