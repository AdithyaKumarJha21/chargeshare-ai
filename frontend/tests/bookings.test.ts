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

import { createBooking } from '../src/lib/bookings';
import { ApiError } from '../src/lib/api';
import { messageFromError } from '../src/lib/errors';

describe('createBooking', () => {
  beforeEach(() => {
    mockApiFetch.mockReset();
    mockApiFetch.mockResolvedValue({
      id: 'booking-id',
      simulated_estimated_cost: 100,
      simulated_cancellation_fee: 0,
    });
  });

  it('rejects a naive timestamp before calling fetch', async () => {
    await expect(
      createBooking({
        charger_id: 'charger-id',
        vehicle_id: 'vehicle-id',
        start_time: '2026-10-22T10:00:00',
        end_time: '2026-10-22T12:00:00Z',
      }),
    ).rejects.toMatchObject({ status: 422 });
    expect(mockApiFetch).not.toHaveBeenCalled();
  });

  it('rejects an end time before the start time before calling fetch', async () => {
    await expect(
      createBooking({
        charger_id: 'charger-id',
        vehicle_id: 'vehicle-id',
        start_time: '2026-10-22T12:00:00Z',
        end_time: '2026-10-22T10:00:00Z',
      }),
    ).rejects.toMatchObject({ status: 422 });
    expect(mockApiFetch).not.toHaveBeenCalled();
  });

  it('sends the expected JSON booking body', async () => {
    const body = {
      charger_id: 'charger-id',
      vehicle_id: 'vehicle-id',
      start_time: '2026-10-22T10:00:00+05:30',
      end_time: '2026-10-22T12:00:00+05:30',
    };

    await createBooking(body);

    expect(mockApiFetch).toHaveBeenCalledWith('/bookings', {
      method: 'POST',
      body: JSON.stringify(body),
    });
  });

  describe('messageFromError', () => {
    it('formats the first FastAPI 422 validation message', () => {
      const error = new ApiError(422, [
        { type: 'value_error', loc: ['body'], msg: 'Invalid booking window' },
      ] as unknown as string);

      expect(messageFromError(error)).toBe(
        'Check the booking details: Invalid booking window',
      );
    });

    it('formats booking conflicts as a user-facing message', () => {
      expect(messageFromError(new ApiError(409, 'This time overlaps an existing booking'))).toBe(
        'This time overlaps an existing booking',
      );
    });
  });
});
