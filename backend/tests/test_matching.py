from datetime import datetime, timezone

import pytest

from app.matching.filters import filter_candidates
from app.matching.haversine import haversine_km
from app.matching.models import CandidateCharger, SearchRequest
from app.matching.ranking import rank
from app.matching.scoring import WEIGHTS, score_candidate


def candidate(candidate_id: str = "charger-a", **overrides) -> CandidateCharger:
    data = {
        "id": candidate_id,
        "title": "Public charger",
        "public_latitude": 12.9716,
        "public_longitude": 77.5946,
        "connector_type": "type2",
        "power_kw": 7.2,
        "price_per_hour": 200,
        "currency": "INR",
        "verification_status": "self_reported",
        "status": "active",
        "available_slot_covers_window": True,
        "has_overlapping_booking": False,
    }
    data.update(overrides)
    return CandidateCharger(**data)


def request(**overrides) -> SearchRequest:
    data = {
        "lat": 12.9716,
        "lng": 77.5946,
        "radius_km": 10,
        "connector_type": "type2",
        "min_power_kw": 7,
        "max_price": 250,
        "start_time": datetime(2026, 1, 1, 10, tzinfo=timezone.utc),
        "end_time": datetime(2026, 1, 1, 12, tzinfo=timezone.utc),
    }
    data.update(overrides)
    return SearchRequest(**data)


def test_haversine_known_and_zero_distance():
    assert haversine_km(12.9716, 77.5946, 12.9716, 77.5946) == 0
    assert haversine_km(12.9716, 77.5946, 12.2958, 76.6394) == pytest.approx(124, abs=5)


@pytest.mark.parametrize("latitude,longitude", [(91, 0), (0, 181)])
def test_haversine_rejects_invalid_coordinates(latitude, longitude):
    with pytest.raises(ValueError):
        haversine_km(latitude, longitude, 0, 0)


@pytest.mark.parametrize(
    ("overrides", "expected_reason"),
    [
        ({"status": "inactive"}, "charger is inactive"),
        ({"connector_type": "ccs2"}, "connector type is incompatible"),
        ({"power_kw": 6.9}, "charger power is below the requested minimum"),
        ({"price_per_hour": 251}, "charger price exceeds the requested maximum"),
        ({"available_slot_covers_window": False}, "no available slot covers the requested window"),
        ({"has_overlapping_booking": True}, "charger has an overlapping booking"),
    ],
)
def test_each_hard_filter_excludes_with_its_reason(overrides, expected_reason):
    eligible, excluded = filter_candidates([candidate(**overrides)], request())
    assert not eligible
    assert excluded[0].reasons == [expected_reason]


def test_over_radius_and_incompatible_closest_are_excluded():
    far = candidate("far", public_latitude=13.2, public_longitude=77.5946)
    incompatible_closest = candidate("closest", connector_type="ccs2")
    eligible, excluded = filter_candidates([far, incompatible_closest], request())
    assert not eligible
    assert {item.candidate.id for item in excluded} == {"far", "closest"}
    assert excluded[0].reasons == ["charger is outside the search radius"]


def test_ranking_is_distance_ordered_and_deterministic_with_reasons():
    close = candidate("b", public_latitude=12.9720, public_longitude=77.5946)
    far = candidate("a", public_latitude=12.9800, public_longitude=77.5946)
    eligible, excluded = filter_candidates([far, close, candidate("bad", connector_type="ccs2")], request())
    ranked = rank(eligible, request())
    assert [item.candidate.id for item in ranked] == ["b", "a"]
    assert all(item.reasons for item in ranked)
    assert {item.candidate.id for item in excluded} == {"bad"}


def test_tie_breaking_uses_distance_then_charger_id():
    first = candidate("a")
    second = candidate("b")
    eligible, _ = filter_candidates([second, first], request())
    ranked = rank(eligible, request())
    assert [item.candidate.id for item in ranked] == ["a", "b"]


def test_score_equals_weighted_component_sum_and_weights_sum_to_one():
    eligible, _ = filter_candidates([candidate()], request())
    score, components = score_candidate(eligible[0], request(), eligible)
    assert WEIGHTS.distance + WEIGHTS.availability + WEIGHTS.price + WEIGHTS.power == 1.0
    assert score == pytest.approx(
        WEIGHTS.distance * components.distance
        + WEIGHTS.availability * components.availability
        + WEIGHTS.price * components.price
        + WEIGHTS.power * components.power
    )
