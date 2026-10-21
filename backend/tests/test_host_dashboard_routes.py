from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.auth import AuthenticatedUser, get_current_user
from app.main import app
from app.routes.host_dashboard import get_host_dashboard_repository


HOST_A = str(uuid4())
HOST_B = str(uuid4())
CHARGER_A = uuid4()
CHARGER_B = uuid4()


def charger_row(charger_id, host_id):
    now = datetime.now(timezone.utc)
    return {
        "id": charger_id,
        "host_id": host_id,
        "title": "Host charger",
        "description": None,
        "public_latitude": 12.97,
        "public_longitude": 77.59,
        "private_address": "Private",
        "exact_latitude": 12.97,
        "exact_longitude": 77.59,
        "connector_type": "type2",
        "power_kw": 7.2,
        "price_per_hour": 200,
        "currency": "INR",
        "status": "active",
        "verification_status": "self_reported",
        "access_instructions": None,
        "created_at": now,
        "updated_at": now,
    }


class FakeDashboardRepository:
    def is_host(self, host_id):
        return host_id == HOST_A

    def list_chargers(self, host_id):
        return [charger_row(CHARGER_A, HOST_A)] if host_id == HOST_A else [
            charger_row(CHARGER_B, HOST_B)
        ]

    def list_upcoming(self, host_id, now):
        return []

    def list_history(self, host_id):
        return []

    def completed_costs(self, host_id):
        return [{"estimated_cost": Decimal("275.00")}] if host_id == HOST_A else []


@pytest.fixture
def client():
    user = {"id": HOST_A}
    app.dependency_overrides[get_host_dashboard_repository] = FakeDashboardRepository
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id=user["id"], claims={"sub": user["id"]}
    )
    with TestClient(app) as test_client:
        yield test_client, user
    app.dependency_overrides.clear()


def test_non_host_gets_403(client):
    test_client, user = client
    user["id"] = HOST_B
    assert test_client.get("/host/chargers").status_code == 403


def test_host_sees_only_own_chargers(client):
    response = client[0].get("/host/chargers")
    assert [item["id"] for item in response.json()] == [str(CHARGER_A)]


def test_earnings_are_simulated_and_labeled(client):
    body = client[0].get("/host/earnings").json()
    assert body["simulated"] is True
    assert body["simulated_earnings"] == "250.00"
    assert "Simulated" in body["note"]
