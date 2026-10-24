import { apiFetch, ApiError } from './api';

export type CreateReportBody = {
  booking_id?: string;
  charger_id?: string;
  reason: string;
};

export type Report = {
  id: string;
  reporter_id: string;
  charger_id: string | null;
  booking_id: string | null;
  reason: string;
  status: string;
  created_at: string;
};

function requireId(id: string, label: string): string {
  if (typeof id !== 'string' || id.trim() === '') {
    throw new ApiError(422, `${label} is required`);
  }
  return id;
}

export async function createReport(body: CreateReportBody): Promise<Report> {
  const hasBooking = body.booking_id !== undefined;
  const hasCharger = body.charger_id !== undefined;
  const reason = body.reason.trim();
  if (hasBooking === hasCharger) {
    throw new ApiError(422, 'Exactly one report subject is required');
  }
  const subject = hasBooking
    ? { booking_id: requireId(body.booking_id as string, 'Booking id') }
    : { charger_id: requireId(body.charger_id as string, 'Charger id') };
  if (reason.length < 1 || reason.length > 500) {
    throw new ApiError(422, 'Reason must be between 1 and 500 characters');
  }
  return apiFetch<Report>('/reports', {
    method: 'POST',
    body: JSON.stringify({ ...subject, reason }),
  });
}

export function listMyReports(): Promise<Report[]> {
  return apiFetch<Report[]>('/reports/mine');
}
