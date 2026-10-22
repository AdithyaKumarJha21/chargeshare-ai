from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import AuthenticatedUser, get_current_user
from app.db import get_db_connection
from app.repositories.bookings import (
    AvailabilityNotFoundError,
    BookingNotFoundError,
    BookingRepository,
)
from app.schemas.bookings import BookingCreate, BookingRead
from app.schemas.access import BookingAccessRead
from app.pricing import CancellationNotAllowedError, InvalidDurationError
from app.services.bookings import (
    BookingConflictError,
    BookingService,
    InvalidBookingTransitionError,
)

router = APIRouter(tags=["bookings"])


def get_booking_repository(connection=Depends(get_db_connection)) -> BookingRepository:
    return BookingRepository(connection)


def get_booking_service(
    repository: BookingRepository = Depends(get_booking_repository),
) -> BookingService:
    return BookingService(repository)


BookingServiceDependency = Annotated[BookingService, Depends(get_booking_service)]


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")


def _handle_service_error(error: Exception) -> HTTPException:
    if isinstance(error, BookingNotFoundError):
        return _not_found()
    if isinstance(error, BookingConflictError):
        return HTTPException(status_code=409, detail=str(error))
    if isinstance(error, AvailabilityNotFoundError):
        return HTTPException(status_code=409, detail=str(error))
    if isinstance(error, InvalidBookingTransitionError):
        return HTTPException(status_code=409, detail=str(error))
    if isinstance(error, CancellationNotAllowedError):
        return HTTPException(status_code=400, detail=str(error))
    if isinstance(error, InvalidDurationError):
        return HTTPException(status_code=422, detail=str(error))
    raise error


@router.post("/bookings", response_model=BookingRead, status_code=status.HTTP_201_CREATED)
def create_booking(
    request: BookingCreate,
    service: BookingServiceDependency,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        return service.create_booking(current_user.user_id, request)
    except (
        BookingNotFoundError,
        AvailabilityNotFoundError,
        BookingConflictError,
        InvalidBookingTransitionError,
        CancellationNotAllowedError,
        InvalidDurationError,
    ) as error:
        raise _handle_service_error(error) from error


@router.get("/bookings/{booking_id}/access", response_model=BookingAccessRead)
def get_booking_access(
    booking_id: UUID,
    service: BookingServiceDependency,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    access = service.repository.get_access(booking_id, current_user.user_id)
    if access is None:
        raise _not_found()
    return {**access, "simulated": False}


@router.get("/bookings/mine", response_model=list[BookingRead])
def list_my_bookings(
    service: BookingServiceDependency,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[dict]:
    return service.list_driver_bookings(current_user.user_id)


@router.post("/bookings/{booking_id}/cancel", response_model=BookingRead)
def cancel_booking(
    booking_id: UUID,
    service: BookingServiceDependency,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        return service.cancel_booking(booking_id, current_user.user_id)
    except (
        BookingNotFoundError,
        AvailabilityNotFoundError,
        BookingConflictError,
        InvalidBookingTransitionError,
        CancellationNotAllowedError,
        InvalidDurationError,
    ) as error:
        raise _handle_service_error(error) from error


@router.get("/host/bookings", response_model=list[BookingRead])
def list_host_bookings(
    service: BookingServiceDependency,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[dict]:
    return service.list_host_bookings(current_user.user_id)


@router.post("/host/bookings/{booking_id}/accept", response_model=BookingRead)
def accept_booking(
    booking_id: UUID,
    service: BookingServiceDependency,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        return service.accept_booking(booking_id, current_user.user_id)
    except (
        BookingNotFoundError,
        AvailabilityNotFoundError,
        BookingConflictError,
        InvalidBookingTransitionError,
        CancellationNotAllowedError,
        InvalidDurationError,
    ) as error:
        raise _handle_service_error(error) from error


@router.post("/host/bookings/{booking_id}/reject", response_model=BookingRead)
def reject_booking(
    booking_id: UUID,
    service: BookingServiceDependency,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        return service.reject_booking(booking_id, current_user.user_id)
    except (
        BookingNotFoundError,
        AvailabilityNotFoundError,
        BookingConflictError,
        InvalidBookingTransitionError,
        CancellationNotAllowedError,
        InvalidDurationError,
    ) as error:
        raise _handle_service_error(error) from error
