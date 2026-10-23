import { apiFetch } from './api';

export type HostCharger = {
  id: string;
  host_id: string;
  title: string;
  description: string | null;
  public_latitude: number;
  public_longitude: number;
  private_address: string;
  exact_latitude: number;
  exact_longitude: number;
  connector_type: 'type1' | 'type2' | 'ccs2' | 'chademo';
  power_kw: number;
  price_per_hour: number;
  currency: string;
  status: 'active' | 'inactive';
  verification_status: string;
  access_instructions: string | null;
  created_at: string;
  updated_at: string;
};

export type CreateChargerBody = {
  title: string;
  description?: string | null;
  latitude: number;
  longitude: number;
  private_address: string;
  connector_type: HostCharger['connector_type'];
  power_kw: number;
  price_per_hour: number;
  access_instructions?: string | null;
};

export type UpdateChargerBody = Partial<CreateChargerBody>;

function requireId(id: string): string {
  if (typeof id !== 'string' || id.trim() === '') {
    throw new Error('Charger id is required');
  }
  return encodeURIComponent(id);
}

export function listMyChargers(): Promise<HostCharger[]> {
  return apiFetch<HostCharger[]>('/chargers/mine');
}

export async function getMyCharger(id: string): Promise<HostCharger> {
  return apiFetch<HostCharger>(`/chargers/mine/${requireId(id)}`);
}

export function createCharger(body: CreateChargerBody): Promise<HostCharger> {
  return apiFetch<HostCharger>('/chargers', {
    method: 'POST',
    body: JSON.stringify(body),
  });
}

export async function updateMyCharger(
  id: string,
  body: UpdateChargerBody,
): Promise<HostCharger> {
  return apiFetch<HostCharger>(`/chargers/mine/${requireId(id)}`, {
    method: 'PATCH',
    body: JSON.stringify(body),
  });
}

export async function deactivateCharger(id: string): Promise<HostCharger> {
  return apiFetch<HostCharger>(`/chargers/mine/${requireId(id)}/deactivate`, {
    method: 'POST',
  });
}
