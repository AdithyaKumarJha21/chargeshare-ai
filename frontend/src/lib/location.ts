export type SearchOrigin =
  | { source: 'device' | 'manual'; lat: number; lng: number }
  | { source: 'none' };

type Coordinate = { lat: number; lng: number };

type ResolveSearchOriginParams = {
  permission: 'granted' | 'denied' | 'undetermined';
  position?: Coordinate | null;
  manual?: Coordinate | null;
};

function validCoordinates(value: Coordinate | null | undefined): value is Coordinate {
  return Boolean(
    value &&
      Number.isFinite(value.lat) &&
      value.lat >= -90 &&
      value.lat <= 90 &&
      Number.isFinite(value.lng) &&
      value.lng >= -180 &&
      value.lng <= 180,
  );
}

export function resolveSearchOrigin({
  permission,
  position,
  manual,
}: ResolveSearchOriginParams): SearchOrigin {
  if (permission === 'granted' && validCoordinates(position)) {
    return { source: 'device', lat: position.lat, lng: position.lng };
  }
  if (validCoordinates(manual)) {
    return { source: 'manual', lat: manual.lat, lng: manual.lng };
  }
  return { source: 'none' };
}
