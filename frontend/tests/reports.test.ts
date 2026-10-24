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

import { createReport } from '../src/lib/reports';

describe('report helper', () => {
  beforeEach(() => {
    mockApiFetch.mockReset();
    mockApiFetch.mockResolvedValue({});
  });

  it('rejects a report without exactly one subject before fetch', async () => {
    await expect(createReport({ reason: 'Issue' })).rejects.toMatchObject({ status: 422 });
    expect(mockApiFetch).not.toHaveBeenCalled();
  });

  it('rejects a report with both subjects before fetch', async () => {
    await expect(createReport({
      booking_id: 'booking-id',
      charger_id: 'charger-id',
      reason: 'Issue',
    })).rejects.toMatchObject({ status: 422 });
    expect(mockApiFetch).not.toHaveBeenCalled();
  });

  it('rejects an overly long reason before fetch', async () => {
    await expect(createReport({
      charger_id: 'charger-id',
      reason: 'x'.repeat(501),
    })).rejects.toMatchObject({ status: 422 });
    expect(mockApiFetch).not.toHaveBeenCalled();
  });

  it('sends the exact valid report body', async () => {
    await createReport({
      booking_id: 'booking-id',
      reason: '  Blocked access  ',
    });
    expect(mockApiFetch).toHaveBeenCalledWith('/reports', {
      method: 'POST',
      body: JSON.stringify({
        booking_id: 'booking-id',
        reason: 'Blocked access',
      }),
    });
  });
});
