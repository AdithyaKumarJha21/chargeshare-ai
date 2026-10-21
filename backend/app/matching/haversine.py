from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Return the great-circle distance between two validated coordinates."""
    _validate_coordinate(lat1, lng1)
    _validate_coordinate(lat2, lng2)

    latitude_delta = radians(lat2 - lat1)
    longitude_delta = radians(lng2 - lng1)
    haversine = (
        sin(latitude_delta / 2) ** 2
        + cos(radians(lat1)) * cos(radians(lat2)) * sin(longitude_delta / 2) ** 2
    )
    return EARTH_RADIUS_KM * 2 * asin(sqrt(haversine))


def _validate_coordinate(latitude: float, longitude: float) -> None:
    if not -90 <= latitude <= 90:
        raise ValueError("latitude must be between -90 and 90")
    if not -180 <= longitude <= 180:
        raise ValueError("longitude must be between -180 and 180")
