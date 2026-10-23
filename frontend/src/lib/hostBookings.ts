import { apiFetch } from './api';
import { Booking } from './bookings';

function requireId(id: string): string {
  if (typeof id !== 'string' || id.trim() === '') {
    throw new Error('Booking id is required');
  }
  return encodeURIComponent(id);
}

export function listHostBookings(): Promise<Booking[]> {
  return apiFetch<Booking[]>('/host/bookings');
}

export async function acceptBooking(id: string): Promise<Booking> {
  return apiFetch<Booking>(`/host/bookings/${requireId(id)}/accept`, {
    method: 'POST',
  });
}

export async function rejectBooking(id: string): Promise<Booking> {
  return apiFetch<Booking>(`/host/bookings/${requireId(id)}/reject`, {
    method: 'POST',
  });
}
