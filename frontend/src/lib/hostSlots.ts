import { apiFetch } from './api';
import { validateTimezoneAwareWindow } from './validation';

export type HostSlot = {
  id: string;
  charger_id: string;
  start_time: string;
  end_time: string;
  created_at: string;
};

export type SlotBody = {
  start_time: string;
  end_time: string;
};

function requireId(id: string, label: string): string {
  if (typeof id !== 'string' || id.trim() === '') {
    throw new Error(`${label} is required`);
  }
  return encodeURIComponent(id);
}

export async function listMySlots(chargerId: string): Promise<HostSlot[]> {
  return apiFetch<HostSlot[]>(
    `/chargers/mine/${requireId(chargerId, 'Charger id')}/slots`,
  );
}

export async function createSlot(
  chargerId: string,
  body: SlotBody,
): Promise<HostSlot> {
  validateTimezoneAwareWindow(body.start_time, body.end_time);
  return apiFetch<HostSlot>(
    `/chargers/mine/${requireId(chargerId, 'Charger id')}/slots`,
    { method: 'POST', body: JSON.stringify(body) },
  );
}

export async function deleteSlot(chargerId: string, slotId: string): Promise<void> {
  return apiFetch<void>(
    `/chargers/mine/${requireId(chargerId, 'Charger id')}/slots/${requireId(slotId, 'Slot id')}`,
    { method: 'DELETE' },
  );
}
