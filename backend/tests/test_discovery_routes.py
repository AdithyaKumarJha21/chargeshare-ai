import json

import pytest
from fastapi.testclient import TestClient

from app.auth import AuthenticatedUser, get_current_user, get_jwks_client
from app.config import Settings, get_settings
from app.main import app
from app.matching.models import CandidateCharger
from app.routes.discovery import get_discovery_repository


class FakeDiscoveryRepository:
    def is_driver(self, user_id):
        return user_id == "driver-id"

    def search(self, request):
        return [
            CandidateCharger(
                id="public-charger",
                title="Public charger",
                description="Approximate location only",
                public_latitude=12.9716,
                public_longitude=77.5946,
                connector_type="type2",
                power_kw=7.2,
                price_per_hour=200,
                currency="INR",
                verification_status="self_reported",
                status="active",
                available_slot_covers_window=True,
                has_overlapping_booking=False,
            )
        ]


WINDOW_QUERY = "start_time=2026-01-01T10:00:00Z&end_time=2026-01-01T12:00:00Z"


@pytest.fixture
def client():
    app.dependency_overrides[get_discovery_repository] = FakeDiscoveryRepository
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id="driver-id", claims={"sub": "driver-id"}
    )
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_unauthenticated_nearby_request_returns_401():
    settings = Settings(
        supabase_url="https://project.supabase.co",
        supabase_anon_key="test-anon-key",
        database_url="postgresql://unused",
    )
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_jwks_client] = lambda: object()
    app.dependency_overrides[get_discovery_repository] = FakeDiscoveryRepository
    with TestClient(app) as test_client:
        response = test_client.get(f"/chargers/nearby?lat=12.9&lng=77.5&{WINDOW_QUERY}")
    app.dependency_overrides.clear()
    assert response.status_code == 401


def test_invalid_latitude_returns_422(client):
    assert client.get(f"/chargers/nearby?lat=91&lng=77.5&{WINDOW_QUERY}").status_code == 422


def test_missing_time_window_returns_422(client):
    assert client.get("/chargers/nearby?lat=12.9&lng=77.5").status_code == 422


def test_host_only_user_gets_403_for_nearby(client):
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id="host-id", claims={"sub": "host-id"}
    )
    assert client.get(f"/chargers/nearby?lat=12.9&lng=77.5&{WINDOW_QUERY}").status_code == 403


def test_partial_time_window_returns_422(client):
    response = client.get(
        "/chargers/nearby?lat=12.9&lng=77.5&end_time=2026-01-01T12:00:00Z"
    )
    assert response.status_code == 422


def test_discovery_response_excludes_private_fields(client):
    response = client.get(f"/chargers/nearby?lat=12.9716&lng=77.5946&{WINDOW_QUERY}")
    assert response.status_code == 200
    serialized = json.dumps(response.json())
    for private_field in (
        "private_address",
        "exact_latitude",
        "exact_longitude",
        "access_instructions",
    ):
        assert private_field not in serialized


def test_excluded_entries_contain_no_private_fields(client):
    class ExcludedRepository:
        def is_driver(self, user_id):
            return True

        def search(self, request):
            return [
                CandidateCharger(
                    id="excluded-charger",
                    title="Inactive public charger",
                    public_latitude=12.9716,
                    public_longitude=77.5946,
                    connector_type="type2",
                    power_kw=7.2,
                    price_per_hour=200,
                    currency="INR",
                    verification_status="self_reported",
                    status="inactive",
                    available_slot_covers_window=True,
                    has_overlapping_booking=False,
                )
            ]

    app.dependency_overrides[get_discovery_repository] = ExcludedRepository
    response = client.get(
        f"/chargers/nearby?lat=12.9716&lng=77.5946&include_excluded=true&{WINDOW_QUERY}"
    )
    assert response.status_code == 200
    assert response.json()["excluded"]
    for excluded in response.json()["excluded"]:
        assert set(excluded) <= {"charger_id", "reasons"}
        serialized = json.dumps(excluded)
        for private_field in (
            "private_address",
            "exact_latitude",
            "exact_longitude",
            "access_instructions",
        ):
            assert private_field not in serialized
