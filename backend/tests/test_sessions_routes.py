from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.auth import AuthenticatedUser, get_current_user
from app.main import app
from app.repositories.sessions import (
    SessionConflictError,
    SessionNotFoundError,
    SessionStateError,
)
from app.routes.sessions import get_session_repository


DRIVER = str(uuid4())
OTHER_DRIVER = str(uuid4())
HOST = str(uuid4())
BOOKING_ID = uuid4()
STARTED_AT = datetime.now(timezone.utc) - timedelta(hours=1)


def session_row(status="running"):
    return {
        "id": uuid4(),
        "booking_id": BOOKING_ID,
        "session_status": status,
        "started_at": STARTED_AT,
        "ended_at": None,
        "estimated_energy_kwh": None,
        "estimated_cost": Decimal("110.00"),
        "created_at": STARTED_AT,
    }


class FakeSessionRepository:
    def __init__(self):
        self.session = session_row()

    def start_session(self, driver_id, booking_id, now):
        if driver_id != DRIVER or booking_id != BOOKING_ID:
            raise SessionNotFoundError("Session not found")
        if self.session is not None:
            raise SessionConflictError("A session already exists for this booking")
        return self.session

    def finish_session(self, booking_id, now, actor_id):
        if booking_id != BOOKING_ID or actor_id not in (DRIVER, HOST):
            raise SessionNotFoundError("Session not found")
        if self.session["session_status"] != "running":
            raise SessionStateError("Session is not running")
        return self.session

    def get_session(self, actor_id, booking_id):
        if booking_id != BOOKING_ID or actor_id not in (DRIVER, HOST):
            raise SessionNotFoundError("Session not found")
        return self.session


@pytest.fixture
def client():
    repository = FakeSessionRepository()
    user = {"id": DRIVER}
    app.dependency_overrides[get_session_repository] = lambda: repository
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id=user["id"], claims={"sub": user["id"]}
    )
    with TestClient(app) as test_client:
        yield test_client, user, repository
    app.dependency_overrides.clear()


def test_unauthenticated_start_returns_401():
    app.dependency_overrides[get_session_repository] = lambda: FakeSessionRepository()
    with TestClient(app) as client:
        response = client.post(f"/bookings/{BOOKING_ID}/session/start")
    app.dependency_overrides.clear()
    assert response.status_code == 401


def test_start_on_non_owned_booking_returns_404(client):
    test_client, user, _ = client
    user["id"] = OTHER_DRIVER
    response = test_client.post(f"/bookings/{BOOKING_ID}/session/start")
    assert response.status_code == 404


def test_start_before_booking_start_returns_conflict_or_bad_request(client):
    test_client, _, repository = client
    repository.start_session = lambda *args: (_ for _ in ()).throw(
        SessionStateError("The booking has not started")
    )
    response = test_client.post(f"/bookings/{BOOKING_ID}/session/start")
    assert response.status_code in (400, 409)


def test_finish_non_running_session_returns_409(client):
    test_client, _, repository = client
    repository.session["session_status"] = "finished"
    response = test_client.post(f"/bookings/{BOOKING_ID}/session/finish")
    assert response.status_code == 409


def test_session_response_has_simulation_labels(client):
    test_client, _, repository = client
    response = test_client.get(f"/bookings/{BOOKING_ID}/session")
    assert response.status_code == 200
    body = response.json()
    assert body["simulated"] is True
    assert "simulated_energy_kwh" in body
    assert "simulated_cost" in body
