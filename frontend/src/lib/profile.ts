import { apiFetch, ApiError } from './api';

export type Role = 'is_host' | 'is_driver';

export type Profile = {
  id: string;
  name: string;
  phone: string | null;
  is_host: boolean;
  is_driver: boolean;
};

export type ProfileResult = {
  profile: Profile | null;
  profileNotReady: boolean;
};

const PROFILE_RETRY_LIMIT = 3;
const PROFILE_RETRY_DELAY_MS = 1000;

function wait(milliseconds: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

export async function getProfile(): Promise<ProfileResult> {
  for (let attempt = 0; attempt < PROFILE_RETRY_LIMIT; attempt += 1) {
    try {
      return {
        profile: await apiFetch<Profile>('/profiles/me'),
        profileNotReady: false,
      };
    } catch (error) {
      if (!(error instanceof ApiError) || error.status !== 404) {
        throw error;
      }
      if (attempt < PROFILE_RETRY_LIMIT - 1) {
        await wait(PROFILE_RETRY_DELAY_MS);
      }
    }
  }

  return { profile: null, profileNotReady: true };
}

export async function setRole(role: Role): Promise<Profile> {
  return apiFetch<Profile>('/profiles/me/roles', {
    method: 'POST',
    body: JSON.stringify({ role }),
  });
}
