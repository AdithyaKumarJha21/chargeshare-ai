import { apiFetch, ApiError } from './api';
import { buildQuery } from './query';

export type NearbySearchParams = {
  lat: number;
  lng: number;
  radius_km?: number;
  connector_type?: 'type1' | 'type2' | 'ccs2' | 'chademo';
  min_power_kw?: number;
  max_price?: number;
  start_time: string;
  end_time: string;
  include_excluded?: boolean;
};

export type NearbySearchResponse = {
  results: Array<{
    charger: {
      id: string;
      title: string;
      description: string | null;
      public_latitude: number;
      public_longitude: number;
      connector_type: NearbySearchParams['connector_type'];
      power_kw: number;
      price_per_hour: number;
      currency: string;
      verification_status: string;
      status: 'active' | 'inactive';
    };
    distance_km: number;
    score: number;
    components: {
      distance: number;
      availability: number;
      price: number;
      power: number;
    };
    reasons: string[];
  }>;
  excluded_count: number;
  excluded?: Array<{ charger_id: string; reasons: string[] }>;
};

const TIMEZONE_SUFFIX = /(Z|[+-]\d{2}:\d{2})$/i;

function invalidSearch(detail: string): never {
  throw new ApiError(422, detail);
}

function validateTimezoneAwareDate(value: string, field: string): number {
  if (!TIMEZONE_SUFFIX.test(value)) {
    return invalidSearch(`${field} must include an explicit timezone`);
  }

  const timestamp = Date.parse(value);
  if (Number.isNaN(timestamp)) {
    return invalidSearch(`${field} must be a valid date`);
  }
  return timestamp;
}

export async function searchNearby(
  params: NearbySearchParams,
): Promise<NearbySearchResponse> {
  if (!Number.isFinite(params.lat) || params.lat < -90 || params.lat > 90) {
    invalidSearch('lat must be between -90 and 90');
  }
  if (!Number.isFinite(params.lng) || params.lng < -180 || params.lng > 180) {
    invalidSearch('lng must be between -180 and 180');
  }
  if (
    params.radius_km !== undefined &&
    (!Number.isFinite(params.radius_km) ||
      params.radius_km <= 0 ||
      params.radius_km > 25)
  ) {
    invalidSearch('radius_km must be greater than 0 and at most 25');
  }
  if (
    params.min_power_kw !== undefined &&
    (!Number.isFinite(params.min_power_kw) || params.min_power_kw <= 0)
  ) {
    invalidSearch('min_power_kw must be greater than 0');
  }
  if (
    params.max_price !== undefined &&
    (!Number.isFinite(params.max_price) || params.max_price < 0)
  ) {
    invalidSearch('max_price must be non-negative');
  }

  const start = validateTimezoneAwareDate(params.start_time, 'start_time');
  const end = validateTimezoneAwareDate(params.end_time, 'end_time');
  if (end <= start) {
    invalidSearch('end_time must be after start_time');
  }

  return apiFetch<NearbySearchResponse>(
    `/chargers/nearby${buildQuery(params)}`,
  );
}
