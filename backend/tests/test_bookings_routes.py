from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.auth import AuthenticatedUser, get_current_user
from app.main import app
from app.repositories.bookings import BookingNotFoundError
from app.routes.bookings import get_booking_repository
from app.services.bookings import BookingConflictError


DRIVER = str(uuid4())
HOST_A = str(uuid4())
HOST_B = str(uuid4())
BOOKING_ID = uuid4()
CHARGER_ID = uuid4()
VEHICLE_ID = uuid4()
START = datetime.now(timezone.utc) + timedelta(days=1)


def booking_row(status: str = "pending", driver_id: str = DRIVER) -> dict:
    return {
        "id": BOOKING_ID,
        "driver_id": UUID(driver_id),
        "charger_id": CHARGER_ID,
        "vehicle_id": VEHICLE_ID,
        "start_time": START,
        "end_time": START + timedelta(hours=1),
        "status": status,
        "estimated_cost": Decimal("110.00"),
        "cancellation_fee": Decimal("0.00"),
        "created_at": START,
        "updated_at": START,
    }


class FakeBookingRepository:
    def __init__(self):
        self.booking = booking_row()

    def create_booking(self, driver_id, charger_id, vehicle_id, start_time, end_time, cost_calculator):
        if vehicle_id != VEHICLE_ID:
            raise BookingNotFoundError("Vehicle not found")
        return self.booking

    def list_for_driver(self, driver_id):
        return [self.booking] if driver_id == DRIVER else []

    def list_for_host(self, host_id):
        return [self.booking] if host_id == HOST_A else []

    def get_for_driver(self, booking_id, driver_id):
        if booking_id == BOOKING_ID and driver_id == DRIVER:
            return self.booking
        return None

    def get_for_host(self, booking_id, host_id):
        if booking_id == BOOKING_ID and host_id == HOST_A:
            return self.booking
        return None

    def transition_booking(self, booking_id, actor_id, new_status, actor_role, cancellation_fee_value=None):
        allowed_from = {
            ("driver", "cancelled"): ("pending", "confirmed"),
            ("host", "confirmed"): ("pending",),
            ("host", "rejected"): ("pending",),
        }[(actor_role, new_status)]
        if self.booking["status"] not in allowed_from:
            return None
        self.booking["status"] = new_status
        if cancellation_fee_value is not None:
            self.booking["cancellation_fee"] = cancellation_fee_value
        return self.booking


@pytest.fixture
def client():
    repository = FakeBookingRepository()
    user = {"id": DRIVER}
    app.dependency_overrides[get_booking_repository] = lambda: repository
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id=user["id"], claims={"sub": user["id"]}
    )
    with TestClient(app) as test_client:
        yield test_client, user, repository
    app.dependency_overrides.clear()


def payload(**overrides):
    value = {
        "charger_id": str(CHARGER_ID),
        "vehicle_id": str(VEHICLE_ID),
        "start_time": "2026-01-01T12:00:00Z",
        "end_time": "2026-01-01T13:00:00Z",
    }
    value.update(overrides)
    return value


def test_unauthenticated_booking_returns_401():
    repository = FakeBookingRepository()
    app.dependency_overrides[get_booking_repository] = lambda: repository
    with TestClient(app) as client:
        response = client.post("/bookings", json=payload())
    app.dependency_overrides.clear()
    assert response.status_code == 401


def test_missing_vehicle_returns_404(client):
    test_client, _, _ = client
    response = test_client.post("/bookings", json=payload(vehicle_id=str(uuid4())))
    assert response.status_code == 404


def test_booking_response_includes_simulation_labels(client):
    test_client, _, _ = client
    response = test_client.post("/bookings", json=payload())
    assert response.status_code == 201
    body = response.json()
    assert body["simulated"] is True
    assert body["simulated_estimated_cost"] == body["estimated_cost"]
    assert body["simulated_cancellation_fee"] == body["cancellation_fee"]


def test_overlap_maps_to_409(client, monkeypatch):
    test_client, _, repository = client

    def conflict(*args, **kwargs):
        raise BookingConflictError("This time overlaps an existing booking")

    repository.create_booking = conflict
    response = test_client.post("/bookings", json=payload())
    assert response.status_code == 409
    assert response.json()["detail"] == "This time overlaps an existing booking"


def test_accepting_cancelled_booking_returns_409(client):
    test_client, user, repository = client
    repository.booking["status"] = "cancelled"
    user["id"] = HOST_A
    response = test_client.post(f"/host/bookings/{BOOKING_ID}/accept")
    assert response.status_code == 409


def test_non_owner_host_returns_404(client):
    test_client, user, _ = client
    user["id"] = HOST_B
    response = test_client.post(f"/host/bookings/{BOOKING_ID}/accept")
    assert response.status_code == 404
