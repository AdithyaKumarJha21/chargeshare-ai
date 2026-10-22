export function isBookingStarted(startTime: string, now = Date.now()): boolean {
  return Date.parse(startTime) <= now;
}

export function bookingTimeLabel(
  status: string,
  started: boolean,
): 'Started' | 'Past' | null {
  if (!started) return null;
  return status === 'confirmed' ? 'Started' : 'Past';
}
