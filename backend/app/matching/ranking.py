from app.matching.models import EligibleCandidate, RankedCharger, SearchRequest
from app.matching.scoring import score_candidate


def rank(candidates: list[EligibleCandidate], request: SearchRequest) -> list[RankedCharger]:
    """Rank only hard-filtered candidates with deterministic tie-breaking."""
    ranked = []
    for eligible in candidates:
        score, components = score_candidate(eligible, request, candidates)
        ranked.append(
            RankedCharger(
                candidate=eligible.candidate,
                distance_km=eligible.distance_km,
                score=score,
                components=components,
                reasons=_reasons(eligible, request),
            )
        )
    return sorted(
        ranked,
        key=lambda item: (-item.score, item.distance_km, item.candidate.id),
    )


def _reasons(eligible: EligibleCandidate, request: SearchRequest) -> list[str]:
    candidate = eligible.candidate
    currency = "₹" if candidate.currency == "INR" else f"{candidate.currency} "
    reasons = [f"{eligible.distance_km:.1f} km away"]
    if request.start_time is not None and request.end_time is not None:
        reasons.append(
            f"fits your {request.start_time:%H:%M}–{request.end_time:%H:%M} window"
        )
    else:
        reasons.append("available for the requested time")
    if request.max_price is not None:
        reasons.append(
            f"{currency}{candidate.price_per_hour:g}/hr, within your {currency}{request.max_price:g} limit"
        )
    else:
        reasons.append(f"{currency}{candidate.price_per_hour:g}/hr")
    if request.min_power_kw is not None:
        reasons.append(
            f"{candidate.power_kw:g} kW, meets your {request.min_power_kw:g} kW minimum"
        )
    else:
        reasons.append(f"{candidate.power_kw:g} kW charging power")
    return reasons
