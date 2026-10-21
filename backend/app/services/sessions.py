from datetime import datetime
from uuid import UUID

from app.repositories.sessions import (
    SessionConflictError,
    SessionNotFoundError,
    SessionNotStartedError,
    SessionRepository,
    SessionStateError,
)


class SessionService:
    def __init__(self, repository: SessionRepository):
        self.repository = repository

    def start_session(self, driver_id: str, booking_id: UUID, now: datetime) -> dict:
        return self._response(self.repository.start_session(driver_id, booking_id, now))

    def finish_session(self, actor_id: str, booking_id: UUID, now: datetime) -> dict:
        return self._response(self.repository.finish_session(booking_id, now, actor_id))

    def get_session(self, actor_id: str, booking_id: UUID) -> dict:
        return self._response(self.repository.get_session(actor_id, booking_id))

    @staticmethod
    def _response(session: dict) -> dict:
        return {
            "id": session["id"],
            "booking_id": session["booking_id"],
            "session_status": session["session_status"],
            "started_at": session["started_at"],
            "ended_at": session["ended_at"],
            "simulated_energy_kwh": session["estimated_energy_kwh"],
            "simulated_cost": session["estimated_cost"],
            "simulated": True,
            "created_at": session["created_at"],
        }


__all__ = [
    "SessionConflictError",
    "SessionNotFoundError",
    "SessionNotStartedError",
    "SessionService",
    "SessionStateError",
]
