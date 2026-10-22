import { ApiError } from './api';

const TIMEZONE_SUFFIX = /(Z|[+-]\d{2}:\d{2})$/i;

export function validateTimezoneAwareWindow(
  startTime: string,
  endTime: string,
): void {
  if (!TIMEZONE_SUFFIX.test(startTime) || Number.isNaN(Date.parse(startTime))) {
    throw new ApiError(422, 'start_time must be a valid timezone-aware date');
  }
  if (!TIMEZONE_SUFFIX.test(endTime) || Number.isNaN(Date.parse(endTime))) {
    throw new ApiError(422, 'end_time must be a valid timezone-aware date');
  }
  if (Date.parse(endTime) <= Date.parse(startTime)) {
    throw new ApiError(422, 'end_time must be after start_time');
  }
}
