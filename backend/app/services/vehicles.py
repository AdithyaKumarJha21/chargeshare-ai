from uuid import UUID

from app.repositories.vehicles import VehicleRepository


class VehicleService:
    def __init__(self, repository: VehicleRepository):
        self.repository = repository

    def create(self, user_id: str, vehicle_model: str, connector_type: str) -> dict:
        vehicle = self.repository.create(user_id, vehicle_model, connector_type)
        if vehicle is None:
            raise VehicleNotFoundError("Driver role is required")
        return vehicle

    def list_owned(self, user_id: str) -> list[dict]:
        return self.repository.list_owned(user_id)

    def delete(self, vehicle_id: UUID, user_id: str) -> None:
        self.repository.delete_owned(vehicle_id, user_id)


class VehicleNotFoundError(LookupError):
    pass
