from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.auth import AuthenticatedUser, get_current_user
from app.main import app
from app.routes.chargers import get_charger_repository
from app.schemas.chargers import ChargerPublicRead

HOST_A = str(uuid4())
HOST_B = str(uuid4())
DRIVER = str(uuid4())


class FakeChargerRepository:
    def __init__(self, hosts: set[str]):
        self.hosts = hosts
        self.chargers: dict[UUID, dict] = {}

    def is_host(self, user_id: str) -> bool:
        return user_id in self.hosts

    def create(self, host_id: str, values: dict) -> dict:
        charger_id = uuid4()
        now = datetime.now(timezone.utc)
        charger = {
            "id": charger_id,
            "host_id": UUID(host_id),
            **values,
            "currency": "INR",
            "status": "active",
            "verification_status": "self_reported",
            "created_at": now,
            "updated_at": now,
        }
        self.chargers[charger_id] = charger
        return charger

    def list_owned(self, host_id: str) -> list[dict]:
        return [c for c in self.chargers.values() if str(c["host_id"]) == host_id]

    def get_owned(self, charger_id: UUID, host_id: str) -> dict | None:
        charger = self.chargers.get(charger_id)
        return charger if charger and str(charger["host_id"]) == host_id else None

    def update_owned(self, charger_id: UUID, host_id: str, values: dict) -> dict | None:
        charger = self.get_owned(charger_id, host_id)
        if charger is None:
            return None
        charger.update(values)
        charger["updated_at"] = datetime.now(timezone.utc)
        return charger

    def deactivate_owned(self, charger_id: UUID, host_id: str) -> dict | None:
        return self.update_owned(charger_id, host_id, {"status": "inactive"})


@pytest.fixture
def repository() -> FakeChargerRepository:
    return FakeChargerRepository(hosts={HOST_A, HOST_B})


@pytest.fixture
def client(repository):
    active_user = {"id": HOST_A}
    app.dependency_overrides[get_charger_repository] = lambda: repository
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id=active_user["id"], claims={"sub": active_user["id"]}
    )
    with TestClient(app) as test_client:
        yield test_client, active_user
    app.dependency_overrides.clear()


def charger_payload(**overrides) -> dict:
    payload = {
        "title": "Apartment parking charger",
        "description": "Covered parking",
        "latitude": 12.971678,
        "longitude": 77.594566,
        "private_address": "42 Example Road, Bengaluru",
        "connector_type": "type2",
        "power_kw": 7.2,
        "price_per_hour": 100,
        "access_instructions": "Call on arrival",
    }
    payload.update(overrides)
    return payload


def create_charger(client: TestClient) -> dict:
    response = client.post("/chargers", json=charger_payload())
    assert response.status_code == 201
    return response.json()


def test_non_host_cannot_create_charger(client):
    test_client, active_user = client
    active_user["id"] = DRIVER
    response = test_client.post("/chargers", json=charger_payload())
    assert response.status_code == 403


def test_host_creates_charger_with_rounded_public_coordinates(client):
    test_client, _ = client
    charger = create_charger(test_client)
    assert charger["public_latitude"] == 12.97
    assert charger["public_longitude"] == 77.59
    assert charger["exact_latitude"] == pytest.approx(12.971678)
    assert charger["exact_longitude"] == pytest.approx(77.594566)


def test_host_cannot_read_update_or_deactivate_another_hosts_charger(client, repository):
    test_client, active_user = client
    active_user["id"] = HOST_B
    other_charger = create_charger(test_client)
    active_user["id"] = HOST_A
    charger_id = other_charger["id"]

    assert test_client.get(f"/chargers/mine/{charger_id}").status_code == 404
    assert test_client.patch(f"/chargers/mine/{charger_id}", json={"title": "New title"}).status_code == 404
    assert test_client.post(f"/chargers/mine/{charger_id}/deactivate").status_code == 404


def test_public_schema_excludes_private_fields(client):
    test_client, _ = client
    owner_charger = create_charger(test_client)
    public_payload = ChargerPublicRead.model_validate(owner_charger).model_dump()
    for private_key in (
        "private_address",
        "exact_latitude",
        "exact_longitude",
        "access_instructions",
    ):
        assert private_key not in public_payload


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("latitude", 91),
        ("longitude", 181),
        ("power_kw", 0),
        ("price_per_hour", -1),
        ("connector_type", "unsupported"),
        ("title", ""),
    ],
)
def test_invalid_charger_values_are_rejected(client, field, value):
    test_client, _ = client
    response = test_client.post("/chargers", json=charger_payload(**{field: value}))
    assert response.status_code == 422
