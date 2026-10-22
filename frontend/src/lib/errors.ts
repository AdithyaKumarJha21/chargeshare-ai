import { ApiError } from './api';

export function messageFromError(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return 'Something went wrong. Please try again.';
  }
  if (error.status === 409) {
    return 'This time overlaps an existing booking';
  }
  if (error.status === 404) {
    return 'Vehicle or charger not found';
  }

  const detail: unknown = error.detail;
  if (error.status === 422 && Array.isArray(detail)) {
    const message = detail.find(
      (item): item is { msg: string } =>
        typeof item === 'object' &&
        item !== null &&
        'msg' in item &&
        typeof item.msg === 'string',
    )?.msg;
    if (message) {
      return `Check the booking details: ${message}`;
    }
  }
  if (typeof detail === 'string') {
    return detail;
  }
  return 'Something went wrong. Please try again.';
}
