from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import AuthenticatedUser, get_current_user
from app.db import get_db_connection
from app.repositories.chargers import ChargerRepository
from app.schemas.chargers import (
    ChargerCreate,
    ChargerOwnerRead,
    ChargerPublicRead,
    ChargerUpdate,
)

router = APIRouter(prefix="/chargers", tags=["chargers"])


def get_charger_repository(
    connection=Depends(get_db_connection),
) -> ChargerRepository:
    return ChargerRepository(connection)


def require_host(
    current_user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    repository: Annotated[ChargerRepository, Depends(get_charger_repository)],
) -> tuple[AuthenticatedUser, ChargerRepository]:
    if not repository.is_host(current_user.user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Host role is required",
        )
    return current_user, repository


HostContext = Annotated[tuple[AuthenticatedUser, ChargerRepository], Depends(require_host)]


def _round_public_coordinate(value: float) -> float:
    return round(value, 2)


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Charger not found")


@router.post("", response_model=ChargerOwnerRead, status_code=status.HTTP_201_CREATED)
def create_charger(payload: ChargerCreate, context: HostContext) -> dict:
    current_user, repository = context
    values = payload.model_dump()
    latitude = values.pop("latitude")
    longitude = values.pop("longitude")
    values.update(
        exact_latitude=latitude,
        exact_longitude=longitude,
        public_latitude=_round_public_coordinate(latitude),
        public_longitude=_round_public_coordinate(longitude),
    )
    charger = repository.create(current_user.user_id, values)
    if charger is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Host role is required",
        )
    return charger


@router.get("/mine", response_model=list[ChargerOwnerRead])
def list_my_chargers(context: HostContext) -> list[dict]:
    current_user, repository = context
    return repository.list_owned(current_user.user_id)


@router.get("/mine/{charger_id}", response_model=ChargerOwnerRead)
def get_my_charger(charger_id: UUID, context: HostContext) -> dict:
    current_user, repository = context
    charger = repository.get_owned(charger_id, current_user.user_id)
    if charger is None:
        raise _not_found()
    return charger


@router.patch("/mine/{charger_id}", response_model=ChargerOwnerRead)
def update_my_charger(
    charger_id: UUID, payload: ChargerUpdate, context: HostContext
) -> dict:
    current_user, repository = context
    existing = repository.get_owned(charger_id, current_user.user_id)
    if existing is None:
        raise _not_found()

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")

    latitude = changes.pop("latitude", None)
    longitude = changes.pop("longitude", None)
    if latitude is not None or longitude is not None:
        exact_latitude = latitude if latitude is not None else existing["exact_latitude"]
        exact_longitude = longitude if longitude is not None else existing["exact_longitude"]
        changes.update(
            exact_latitude=exact_latitude,
            exact_longitude=exact_longitude,
            public_latitude=_round_public_coordinate(exact_latitude),
            public_longitude=_round_public_coordinate(exact_longitude),
        )

    charger = repository.update_owned(charger_id, current_user.user_id, changes)
    if charger is None:
        raise _not_found()
    return charger


@router.post("/mine/{charger_id}/deactivate", response_model=ChargerOwnerRead)
def deactivate_my_charger(charger_id: UUID, context: HostContext) -> dict:
    current_user, repository = context
    charger = repository.deactivate_owned(charger_id, current_user.user_id)
    if charger is None:
        raise _not_found()
    return charger
