import { apiFetch } from './api';
import { validateTimezoneAwareWindow } from './validation';

export type CreateBookingBody = {
  charger_id: string;
  vehicle_id: string;
  start_time: string;
  end_time: string;
};

export type Booking = CreateBookingBody & {
  id: string;
  driver_id: string;
  status: string;
  estimated_cost: number;
  cancellation_fee: number;
  simulated: boolean;
  simulated_estimated_cost: number;
  simulated_cancellation_fee: number;
  created_at: string;
  updated_at: string;
};

export async function createBooking(body: CreateBookingBody): Promise<Booking> {
  validateTimezoneAwareWindow(body.start_time, body.end_time);
  return apiFetch<Booking>('/bookings', {
    method: 'POST',
    body: JSON.stringify(body),
  });
}

export function listMyBookings(): Promise<Booking[]> {
  return apiFetch<Booking[]>('/bookings/mine');
}

export function cancelBooking(id: string): Promise<Booking> {
  return apiFetch<Booking>(`/bookings/${encodeURIComponent(id)}/cancel`, {
    method: 'POST',
  });
}
