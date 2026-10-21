from datetime import datetime, timezone
from uuid import UUID

from psycopg.errors import ExclusionViolation

from app.pricing import (
    CancellationNotAllowedError,
    cancellation_fee,
    calculate_estimate,
)
from app.repositories.bookings import (
    BookingNotFoundError,
    BookingRepository,
)


class BookingConflictError(RuntimeError):
    pass


class InvalidBookingTransitionError(RuntimeError):
    pass


class BookingService:
    def __init__(self, repository: BookingRepository):
        self.repository = repository

    def create_booking(self, driver_id: str, request) -> dict:
        try:
            return self.repository.create_booking(
                driver_id=driver_id,
                charger_id=request.charger_id,
                vehicle_id=request.vehicle_id,
                start_time=request.start_time,
                end_time=request.end_time,
                cost_calculator=calculate_estimate,
            )
        except ExclusionViolation as error:
            raise BookingConflictError(
                "This time overlaps an existing booking"
            ) from error

    def list_driver_bookings(self, driver_id: str) -> list[dict]:
        return self.repository.list_for_driver(driver_id)

    def list_host_bookings(self, host_id: str) -> list[dict]:
        return self.repository.list_for_host(host_id)

    def cancel_booking(self, booking_id: UUID, driver_id: str) -> dict:
        booking = self.repository.get_for_driver(booking_id, driver_id)
        if booking is None:
            raise BookingNotFoundError("Booking not found")
        if booking["status"] not in ("pending", "confirmed"):
            raise InvalidBookingTransitionError("Booking cannot be cancelled")
        fee = cancellation_fee(
            booking["estimated_cost"],
            booking["start_time"],
            datetime.now(timezone.utc),
        )
        updated = self.repository.transition_booking(
            booking_id,
            driver_id,
            "cancelled",
            "driver",
            fee,
        )
        if updated is None:
            raise InvalidBookingTransitionError("Booking cannot be cancelled")
        return updated

    def accept_booking(self, booking_id: UUID, host_id: str) -> dict:
        return self._host_transition(booking_id, host_id, "confirmed")

    def reject_booking(self, booking_id: UUID, host_id: str) -> dict:
        return self._host_transition(booking_id, host_id, "rejected")

    def _host_transition(self, booking_id: UUID, host_id: str, new_status: str) -> dict:
        booking = self.repository.get_for_host(booking_id, host_id)
        if booking is None:
            raise BookingNotFoundError("Booking not found")
        updated = self.repository.transition_booking(
            booking_id,
            host_id,
            new_status,
            "host",
        )
        if updated is None:
            raise InvalidBookingTransitionError("Booking cannot be transitioned")
        return updated
