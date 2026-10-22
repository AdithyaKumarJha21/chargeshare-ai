from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import AuthenticatedUser, get_current_user
from app.db import get_db_connection
from app.repositories.availability import (
    AvailabilityRepository,
    SlotBookingConflictError,
    SlotNotFoundError,
    SlotOverlapError,
)
from app.schemas.availability import SlotCreate, SlotRead
from app.schemas.availability import AvailabilityResponse
from app.services.availability import AvailabilityService

router = APIRouter(tags=["availability"])


def get_availability_repository(
    connection=Depends(get_db_connection),
) -> AvailabilityRepository:
    return AvailabilityRepository(connection)


def require_host(
    current_user: AuthenticatedUser = Depends(get_current_user),
    repository: AvailabilityRepository = Depends(get_availability_repository),
) -> tuple[AuthenticatedUser, AvailabilityRepository]:
    if not repository.is_host(current_user.user_id):
        raise HTTPException(status_code=403, detail="Host role is required")
    return current_user, repository


HostContext = Annotated[
    tuple[AuthenticatedUser, AvailabilityRepository], Depends(require_host)
]


def require_driver(
    current_user: AuthenticatedUser = Depends(get_current_user),
    repository: AvailabilityRepository = Depends(get_availability_repository),
) -> tuple[AuthenticatedUser, AvailabilityRepository]:
    if not repository.is_driver(current_user.user_id):
        raise HTTPException(status_code=403, detail="Driver role is required")
    return current_user, repository


@router.get(
    "/chargers/{charger_id}/availability",
    response_model=AvailabilityResponse,
)
def list_public_slots(
    charger_id: UUID,
    start_time: datetime,
    end_time: datetime,
    context: Annotated[
        tuple[AuthenticatedUser, AvailabilityRepository], Depends(require_driver)
    ],
) -> dict:
    if (
        start_time.tzinfo is None
        or start_time.utcoffset() is None
        or end_time.tzinfo is None
        or end_time.utcoffset() is None
        or end_time <= start_time
    ):
        raise HTTPException(
            status_code=422,
            detail="start_time and end_time must be timezone-aware and end_time must be after start_time",
        )
    _, repository = context
    slots = repository.list_public(charger_id, start_time, end_time)
    if slots is None:
        raise HTTPException(status_code=404, detail="Charger not found")
    return {"charger_id": charger_id, "slots": slots}


@router.post(
    "/chargers/mine/{charger_id}/slots",
    response_model=SlotRead,
    status_code=status.HTTP_201_CREATED,
)
def create_slot(charger_id: UUID, payload: SlotCreate, context: HostContext) -> dict:
    user, repository = context
    try:
        return AvailabilityService(repository).create(
            charger_id, user.user_id, payload.start_time, payload.end_time
        )
    except SlotNotFoundError as error:
        raise HTTPException(status_code=404, detail="Charger not found") from error
    except SlotOverlapError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.get("/chargers/mine/{charger_id}/slots", response_model=list[SlotRead])
def list_slots(charger_id: UUID, context: HostContext) -> list[dict]:
    user, repository = context
    try:
        return AvailabilityService(repository).list_owned(charger_id, user.user_id)
    except SlotNotFoundError as error:
        raise HTTPException(status_code=404, detail="Charger not found") from error


@router.delete(
    "/chargers/mine/{charger_id}/slots/{slot_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_slot(charger_id: UUID, slot_id: UUID, context: HostContext) -> None:
    user, repository = context
    try:
        AvailabilityService(repository).delete(charger_id, slot_id, user.user_id)
    except SlotNotFoundError as error:
        raise HTTPException(status_code=404, detail="Slot not found") from error
    except SlotBookingConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
