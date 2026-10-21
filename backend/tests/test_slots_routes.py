from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.auth import AuthenticatedUser, get_current_user
from app.main import app
from app.routes.availability import get_availability_repository
from app.repositories.availability import SlotNotFoundError, SlotOverlapError

HOST_A = str(uuid4())
HOST_B = str(uuid4())
DRIVER = str(uuid4())
CHARGER_ID = uuid4()
SLOT_ID = uuid4()


class FakeAvailabilityRepository:
    def __init__(self):
        self.hosts = {HOST_A, HOST_B}
        self.slots = []

    def is_host(self, user_id):
        return user_id in self.hosts

    def create(self, charger_id, host_id, start_time, end_time):
        if host_id != HOST_A or charger_id != CHARGER_ID:
            raise SlotNotFoundError("Charger not found")
        if any(slot["start_time"] < end_time and slot["end_time"] > start_time for slot in self.slots):
            raise SlotOverlapError("Availability slot overlaps an existing slot")
        slot = {
            "id": SLOT_ID if not self.slots else uuid4(),
            "charger_id": charger_id,
            "start_time": start_time,
            "end_time": end_time,
            "created_at": datetime.now(timezone.utc),
        }
        self.slots.append(slot)
        return slot

    def list_owned(self, charger_id, host_id):
        if charger_id != CHARGER_ID or host_id != HOST_A:
            return None
        return self.slots

    def delete(self, charger_id, slot_id, host_id):
        if charger_id != CHARGER_ID or host_id != HOST_A:
            raise SlotNotFoundError("Slot not found")
        self.slots[:] = [slot for slot in self.slots if slot["id"] != slot_id]


@pytest.fixture
def client():
    repository = FakeAvailabilityRepository()
    active_user = {"id": HOST_A}
    app.dependency_overrides[get_availability_repository] = lambda: repository
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id=active_user["id"], claims={"sub": active_user["id"]}
    )
    with TestClient(app) as test_client:
        yield test_client, active_user
    app.dependency_overrides.clear()


def slot_payload(start="2026-01-01T12:00:00Z", end="2026-01-01T13:00:00Z"):
    return {"start_time": start, "end_time": end}


def test_unauthenticated_slot_returns_401():
    app.dependency_overrides[get_availability_repository] = lambda: FakeAvailabilityRepository()
    with TestClient(app) as client:
        response = client.get(f"/chargers/mine/{CHARGER_ID}/slots")
    app.dependency_overrides.clear()
    assert response.status_code == 401


def test_driver_cannot_create_slot(client):
    test_client, active_user = client
    active_user["id"] = DRIVER
    response = test_client.post(
        f"/chargers/mine/{CHARGER_ID}/slots", json=slot_payload()
    )
    assert response.status_code == 403


def test_non_owner_host_gets_404(client):
    test_client, active_user = client
    active_user["id"] = HOST_B
    response = test_client.get(f"/chargers/mine/{CHARGER_ID}/slots")
    assert response.status_code == 404


def test_overlapping_slot_returns_409(client):
    test_client, _ = client
    assert test_client.post(
        f"/chargers/mine/{CHARGER_ID}/slots", json=slot_payload()
    ).status_code == 201
    response = test_client.post(
        f"/chargers/mine/{CHARGER_ID}/slots",
        json=slot_payload("2026-01-01T12:30:00Z", "2026-01-01T13:30:00Z"),
    )
    assert response.status_code == 409


def test_cors_allows_default_expo_web_origin_and_rejects_unlisted():
    with TestClient(app) as client:
        allowed = client.get("/health", headers={"Origin": "http://localhost:8081"})
        blocked = client.get("/health", headers={"Origin": "https://unlisted.example"})
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:8081"
    assert "access-control-allow-origin" not in blocked.headers
