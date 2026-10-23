import { apiFetch } from './api';
import { Booking } from './bookings';
import { HostCharger } from './hostChargers';

export type HostEarnings = {
  simulated: boolean;
  simulated_earnings: number;
  eligible_booking_count: number;
  currency: string;
  note: string;
};

export function listDashboardChargers(): Promise<HostCharger[]> {
  return apiFetch<HostCharger[]>('/host/chargers');
}

export function listUpcomingBookings(): Promise<Booking[]> {
  return apiFetch<Booking[]>('/host/bookings/upcoming');
}

export function listBookingHistory(): Promise<Booking[]> {
  return apiFetch<Booking[]>('/host/bookings/history');
}

export function getEarnings(): Promise<HostEarnings> {
  return apiFetch<HostEarnings>('/host/earnings');
}
