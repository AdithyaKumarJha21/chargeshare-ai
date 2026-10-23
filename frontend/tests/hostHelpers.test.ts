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

import { createSlot, listMySlots } from '../src/lib/hostSlots';

describe('host helpers', () => {
  beforeEach(() => {
    mockApiFetch.mockReset();
    mockApiFetch.mockResolvedValue({});
  });

  it('rejects empty ids without fetching', async () => {
    await expect(listMySlots('')).rejects.toThrow('Charger id is required');
    expect(mockApiFetch).not.toHaveBeenCalled();
  });

  it('rejects naive slot timestamps before fetching', async () => {
    await expect(createSlot('charger-id', {
      start_time: '2026-10-22T10:00:00',
      end_time: '2026-10-22T12:00:00Z',
    })).rejects.toMatchObject({ status: 422 });
    expect(mockApiFetch).not.toHaveBeenCalled();
  });

  it('sends the exact slot body', async () => {
    const body = {
      start_time: '2026-10-22T10:00:00Z',
      end_time: '2026-10-22T12:00:00Z',
    };
    await createSlot('charger-id', body);
    expect(mockApiFetch).toHaveBeenCalledWith('/chargers/mine/charger-id/slots', {
      method: 'POST',
      body: JSON.stringify(body),
    });
  });
});
