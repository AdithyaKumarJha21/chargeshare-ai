import { beforeEach, describe, expect, it, jest } from '@jest/globals';

const mockApiFetch = jest.fn<(path: string, options?: RequestInit) => Promise<unknown>>();

jest.mock('../src/lib/api', () => ({
  apiFetch: (path: string, options?: RequestInit) => mockApiFetch(path, options),
}));

import { getAccess, getSession, startSession } from '../src/lib/sessions';

describe('session helpers', () => {
  beforeEach(() => {
    mockApiFetch.mockReset();
  });

  it('rejects an empty booking id without fetching', async () => {
    await expect(getAccess('')).rejects.toThrow('Booking id is required');
    await expect(startSession('')).rejects.toThrow('Booking id is required');
    await expect(getSession('')).rejects.toThrow('Booking id is required');
    expect(mockApiFetch).not.toHaveBeenCalled();
  });
});
