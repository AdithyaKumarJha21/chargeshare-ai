from uuid import UUID

from app.repositories.availability import AvailabilityRepository, SlotNotFoundError


class AvailabilityService:
    def __init__(self, repository: AvailabilityRepository):
        self.repository = repository

    def create(self, charger_id: UUID, host_id: str, start_time, end_time) -> dict:
        return self.repository.create(charger_id, host_id, start_time, end_time)

    def list_owned(self, charger_id: UUID, host_id: str) -> list[dict]:
        slots = self.repository.list_owned(charger_id, host_id)
        if slots is None:
            raise SlotNotFoundError("Slot not found")
        return slots

    def delete(self, charger_id: UUID, slot_id: UUID, host_id: str) -> None:
        self.repository.delete(charger_id, slot_id, host_id)
