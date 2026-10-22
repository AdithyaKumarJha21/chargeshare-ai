import { apiFetch } from './api';
import { buildQuery } from './query';

export type Charger = {
  id: string;
  public_latitude: number;
  public_longitude: number;
  title: string;
  description: string | null;
  connector_type: 'type1' | 'type2' | 'ccs2' | 'chademo';
  power_kw: number;
  price_per_hour: number;
  currency: string;
  verification_status: string;
  status: 'active' | 'inactive';
};

export type AvailabilityResponse = {
  charger_id: string;
  slots: Array<{ start_time: string; end_time: string }>;
};

export function getCharger(id: string): Promise<Charger> {
  return apiFetch<Charger>(`/chargers/${encodeURIComponent(id)}`);
}

export function getAvailability(
  id: string,
  startTime: string,
  endTime: string,
): Promise<AvailabilityResponse> {
  return apiFetch<AvailabilityResponse>(
    `/chargers/${encodeURIComponent(id)}/availability${buildQuery({
      start_time: startTime,
      end_time: endTime,
    })}`,
  );
}
