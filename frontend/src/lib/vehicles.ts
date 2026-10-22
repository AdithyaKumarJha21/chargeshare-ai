import { apiFetch } from './api';

export type Vehicle = {
  id: string;
  user_id: string;
  vehicle_model: string;
  connector_type: 'type1' | 'type2' | 'ccs2' | 'chademo';
  created_at: string;
};

export function listVehicles(): Promise<Vehicle[]> {
  return apiFetch<Vehicle[]>('/vehicles/mine');
}

export function createVehicle(body: {
  vehicle_model: string;
  connector_type: Vehicle['connector_type'];
}): Promise<Vehicle> {
  return apiFetch<Vehicle>('/vehicles', {
    method: 'POST',
    body: JSON.stringify(body),
  });
}
