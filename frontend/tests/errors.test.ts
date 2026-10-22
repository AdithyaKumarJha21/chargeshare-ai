import { describe, expect, it } from '@jest/globals';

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
}));

import { ApiError } from '../src/lib/api';
import { messageFromError } from '../src/lib/errors';

describe('messageFromError', () => {
  it('formats the first 422 validation message', () => {
    const error = new ApiError(422, [
      { type: 'value_error', loc: ['body'], msg: 'Invalid booking window' },
    ] as unknown as string);

    expect(messageFromError(error)).toBe(
      'Check the booking details: Invalid booking window',
    );
  });

  it('formats booking conflicts', () => {
    expect(messageFromError(new ApiError(409, 'Conflict'))).toBe(
      'This time overlaps an existing booking',
    );
  });
});
