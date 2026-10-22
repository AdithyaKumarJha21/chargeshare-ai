import { apiFetch } from './api';

export type BookingAccess = {
  booking_id: string;
  status: string;
  private_address: string;
  exact_latitude: number;
  exact_longitude: number;
  access_instructions: string | null;
  simulated: false;
};

export type ChargingSession = {
  id: string;
  booking_id: string;
  session_status: string;
  started_at: string;
  ended_at: string | null;
  simulated_energy_kwh: number | null;
  simulated_cost: number;
  simulated: true;
  created_at: string;
};

function requireBookingId(bookingId: string): string {
  if (typeof bookingId !== 'string' || bookingId.trim() === '') {
    throw new Error('Booking id is required');
  }
  return encodeURIComponent(bookingId);
}

export async function getAccess(bookingId: string): Promise<BookingAccess> {
  return apiFetch<BookingAccess>(`/bookings/${requireBookingId(bookingId)}/access`);
}

export async function startSession(bookingId: string): Promise<ChargingSession> {
  return apiFetch<ChargingSession>(
    `/bookings/${requireBookingId(bookingId)}/session/start`,
    { method: 'POST' },
  );
}

export async function finishSession(bookingId: string): Promise<ChargingSession> {
  return apiFetch<ChargingSession>(
    `/bookings/${requireBookingId(bookingId)}/session/finish`,
    { method: 'POST' },
  );
}

export async function getSession(bookingId: string): Promise<ChargingSession> {
  return apiFetch<ChargingSession>(
    `/bookings/${requireBookingId(bookingId)}/session`,
  );
}
