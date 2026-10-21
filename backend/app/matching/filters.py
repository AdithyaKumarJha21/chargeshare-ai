from app.matching.haversine import haversine_km
from app.matching.models import CandidateCharger, EligibleCandidate, ExcludedCandidate, SearchRequest


def filter_candidates(
    candidates: list[CandidateCharger], request: SearchRequest
) -> tuple[list[EligibleCandidate], list[ExcludedCandidate]]:
    """Apply hard constraints in product-required order before any ranking."""
    eligible: list[EligibleCandidate] = []
    excluded: list[ExcludedCandidate] = []

    for candidate in candidates:
        distance_km = haversine_km(
            request.lat,
            request.lng,
            candidate.public_latitude,
            candidate.public_longitude,
        )
        reason = _exclusion_reason(candidate, request, distance_km)
        if reason is not None:
            excluded.append(ExcludedCandidate(candidate=candidate, reasons=[reason]))
        else:
            eligible.append(EligibleCandidate(candidate=candidate, distance_km=distance_km))
    return eligible, excluded


def _exclusion_reason(
    candidate: CandidateCharger, request: SearchRequest, distance_km: float
) -> str | None:
    if candidate.status != "active":
        return "charger is inactive"
    if request.connector_type is not None and candidate.connector_type != request.connector_type:
        return "connector type is incompatible"
    if request.min_power_kw is not None and candidate.power_kw < request.min_power_kw:
        return "charger power is below the requested minimum"
    if request.max_price is not None and candidate.price_per_hour > request.max_price:
        return "charger price exceeds the requested maximum"
    if distance_km > request.radius_km:
        return "charger is outside the search radius"
    if not candidate.available_slot_covers_window:
        return "no available slot covers the requested window"
    if candidate.has_overlapping_booking:
        return "charger has an overlapping booking"
    return None
