from dataclasses import dataclass

from app.matching.models import EligibleCandidate, ScoreComponents, SearchRequest


@dataclass(frozen=True)
class RankingWeights:
    distance: float = 0.35
    availability: float = 0.25
    price: float = 0.20
    power: float = 0.20


WEIGHTS = RankingWeights()


def score_candidate(
    eligible: EligibleCandidate,
    request: SearchRequest,
    candidates: list[EligibleCandidate],
    weights: RankingWeights = WEIGHTS,
) -> tuple[float, ScoreComponents]:
    prices = [item.candidate.price_per_hour for item in candidates]
    powers = [item.candidate.power_kw for item in candidates]
    distance = _clamp(1 - eligible.distance_km / request.radius_km)
    availability = 1.0 if eligible.candidate.available_slot_covers_window else 0.0
    price = _price_score(eligible.candidate.price_per_hour, request.max_price, prices)
    power = _power_score(eligible.candidate.power_kw, powers)
    components = ScoreComponents(
        distance=distance, availability=availability, price=price, power=power
    )
    score = (
        weights.distance * components.distance
        + weights.availability * components.availability
        + weights.price * components.price
        + weights.power * components.power
    )
    return score, components


def _price_score(price: float, max_price: float | None, prices: list[float]) -> float:
    if max_price is not None:
        return _clamp(1 - price / max_price) if max_price > 0 else float(price == 0)
    if not prices or len(set(prices)) == 1 or max(prices) == 0:
        return 1.0
    return _clamp(1 - price / max(prices))


def _power_score(power: float, powers: list[float]) -> float:
    if not powers or len(set(powers)) == 1 or max(powers) == 0:
        return 1.0
    return _clamp(power / max(powers))


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))
