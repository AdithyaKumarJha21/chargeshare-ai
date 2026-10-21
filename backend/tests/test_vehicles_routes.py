from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.auth import AuthenticatedUser, get_current_user
from app.main import app
from app.routes.vehicles import get_vehicle_repository
from app.repositories.vehicles import VehicleBookingConflictError

DRIVER = str(uuid4())
HOST = str(uuid4())
VEHICLE_ID = uuid4()


class FakeVehicleRepository:
    def __init__(self):
        self.driver_ids = {DRIVER}
        self.vehicles = [{
            "id": VEHICLE_ID,
            "user_id": UUID(DRIVER),
            "vehicle_model": "Example EV",
            "connector_type": "type2",
            "created_at": datetime.now(timezone.utc),
        }]

    def is_driver(self, user_id):
        return user_id in self.driver_ids

    def create(self, user_id, vehicle_model, connector_type):
        vehicle = {
            "id": uuid4(),
            "user_id": UUID(user_id),
            "vehicle_model": vehicle_model,
            "connector_type": connector_type,
            "created_at": datetime.now(timezone.utc),
        }
        self.vehicles.append(vehicle)
        return vehicle

    def list_owned(self, user_id):
        return [vehicle for vehicle in self.vehicles if str(vehicle["user_id"]) == user_id]

    def delete_owned(self, vehicle_id, user_id):
        for vehicle in self.vehicles:
            if vehicle["id"] == vehicle_id and str(vehicle["user_id"]) == user_id:
                self.vehicles.remove(vehicle)
                return
        from app.repositories.vehicles import VehicleNotFoundError
        raise VehicleNotFoundError("Vehicle not found")


@pytest.fixture
def client():
    repository = FakeVehicleRepository()
    active_user = {"id": DRIVER}
    app.dependency_overrides[get_vehicle_repository] = lambda: repository
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id=active_user["id"], claims={"sub": active_user["id"]}
    )
    with TestClient(app) as test_client:
        yield test_client, active_user
    app.dependency_overrides.clear()


def test_unauthenticated_vehicle_returns_401():
    app.dependency_overrides[get_vehicle_repository] = lambda: FakeVehicleRepository()
    with TestClient(app) as client:
        response = client.get("/vehicles/mine")
    app.dependency_overrides.clear()
    assert response.status_code == 401


def test_host_cannot_create_vehicle(client):
    test_client, active_user = client
    active_user["id"] = HOST
    response = test_client.post(
        "/vehicles",
        json={"vehicle_model": "Example EV", "connector_type": "type2"},
    )
    assert response.status_code == 403


def test_driver_can_create_and_list_vehicle(client):
    test_client, _ = client
    response = test_client.post(
        "/vehicles",
        json={"vehicle_model": "Example EV", "connector_type": "ccs2"},
    )
    assert response.status_code == 201
    assert len(test_client.get("/vehicles/mine").json()) == 2
