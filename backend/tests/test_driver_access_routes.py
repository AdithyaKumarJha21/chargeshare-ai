from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.auth import AuthenticatedUser, get_current_user
from app.main import app
from app.repositories.bookings import BookingRepository
from app.routes.availability import get_availability_repository
from app.routes.bookings import get_booking_repository
from app.routes.discovery import get_discovery_repository

DRIVER = str(uuid4())
HOST = str(uuid4())
OTHER = str(uuid4())
CHARGER_ID = uuid4()
BOOKING_ID = uuid4()


class FakeDiscovery:
    def __init__(self, active=True):
        self.active = active

    def is_driver(self, user_id):
        return user_id == DRIVER

    def get_public(self, charger_id):
        if self.active and charger_id == CHARGER_ID:
            return {
                "id": CHARGER_ID,
                "title": "Public charger",
                "description": "Simulated",
                "public_latitude": 12.9,
                "public_longitude": 77.5,
                "connector_type": "type2",
                "power_kw": 7.2,
                "price_per_hour": 100,
                "currency": "INR",
                "verification_status": "self_reported",
                "status": "active",
            }
        return None


class FakeAvailability:
    def is_driver(self, user_id):
        return user_id == DRIVER

    def list_public(self, charger_id, start_time, end_time):
        if charger_id != CHARGER_ID:
            return None
        return [{"start_time": start_time, "end_time": end_time}]


class FakeBookingRepository(BookingRepository):
    def __init__(self):
        self.access = None

    def get_access(self, booking_id, driver_id):
        if booking_id == BOOKING_ID and driver_id == DRIVER:
            return self.access
        return None


@pytest.fixture
def user_client():
    user = {"id": DRIVER}
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id=user["id"], claims={"sub": user["id"]}
    )
    with TestClient(app) as client:
        yield client, user
    app.dependency_overrides.clear()


def test_unauthenticated_public_detail_returns_401():
    app.dependency_overrides[get_discovery_repository] = lambda: FakeDiscovery()
    with TestClient(app) as client:
        response = client.get(f"/chargers/{CHARGER_ID}")
    app.dependency_overrides.clear()
    assert response.status_code == 401


def test_host_only_cannot_use_driver_routes(user_client):
    client, user = user_client
    user["id"] = HOST
    app.dependency_overrides[get_discovery_repository] = lambda: FakeDiscovery()
    app.dependency_overrides[get_availability_repository] = lambda: FakeAvailability()
    assert client.get(f"/chargers/{CHARGER_ID}").status_code == 403
    assert client.get(
        f"/chargers/{CHARGER_ID}/availability",
        params={"start_time": "2026-01-01T10:00:00Z", "end_time": "2026-01-01T12:00:00Z"},
    ).status_code == 403


def test_missing_public_detail_returns_404(user_client):
    client, _ = user_client
    app.dependency_overrides[get_discovery_repository] = lambda: FakeDiscovery(active=False)
    assert client.get(f"/chargers/{uuid4()}").status_code == 404


def test_public_detail_has_no_private_fields(user_client):
    client, _ = user_client
    app.dependency_overrides[get_discovery_repository] = lambda: FakeDiscovery()
    body = client.get(f"/chargers/{CHARGER_ID}").json()
    assert body["id"] == str(CHARGER_ID)
    assert not {"private_address", "exact_latitude", "exact_longitude", "access_instructions"} & body.keys()


def test_public_availability_returns_overlapping_slots(user_client):
    client, _ = user_client
    app.dependency_overrides[get_availability_repository] = lambda: FakeAvailability()
    response = client.get(
        f"/chargers/{CHARGER_ID}/availability",
        params={"start_time": "2026-01-01T10:00:00Z", "end_time": "2026-01-01T12:00:00Z"},
    )
    assert response.status_code == 200
    assert set(response.json()["slots"][0]) == {"start_time", "end_time"}


def test_public_availability_invalid_window_returns_422(user_client):
    client, _ = user_client
    app.dependency_overrides[get_availability_repository] = lambda: FakeAvailability()
    response = client.get(
        f"/chargers/{CHARGER_ID}/availability",
        params={"start_time": "2026-01-01T12:00:00", "end_time": "2026-01-01T10:00:00"},
    )
    assert response.status_code == 422


def test_access_requires_confirmed_booking_driver(user_client):
    client, _ = user_client
    repository = FakeBookingRepository()
    app.dependency_overrides[get_booking_repository] = lambda: repository
    repository.access = None
    assert client.get(f"/bookings/{BOOKING_ID}/access").status_code == 404
    repository.access = {
        "booking_id": BOOKING_ID,
        "status": "confirmed",
        "private_address": "Private",
        "exact_latitude": 12.91,
        "exact_longitude": 77.51,
        "access_instructions": "Call",
    }
    response = client.get(f"/bookings/{BOOKING_ID}/access")
    assert response.status_code == 200
    assert response.json()["simulated"] is False
    assert response.json()["private_address"] == "Private"


def test_unauthenticated_access_returns_401():
    app.dependency_overrides[get_booking_repository] = lambda: FakeBookingRepository()
    with TestClient(app) as client:
        response = client.get(f"/bookings/{BOOKING_ID}/access")
    app.dependency_overrides.clear()
    assert response.status_code == 401


def test_access_non_driver_returns_404(user_client):
    client, user = user_client
    user["id"] = OTHER
    repository = FakeBookingRepository()
    repository.access = {"booking_id": BOOKING_ID, "status": "confirmed"}
    app.dependency_overrides[get_booking_repository] = lambda: repository
    assert client.get(f"/bookings/{BOOKING_ID}/access").status_code == 404
