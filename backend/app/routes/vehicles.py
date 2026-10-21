from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import AuthenticatedUser, get_current_user
from app.db import get_db_connection
from app.repositories.vehicles import (
    VehicleBookingConflictError,
    VehicleNotFoundError as RepositoryVehicleNotFoundError,
    VehicleRepository,
)
from app.schemas.vehicles import VehicleCreate, VehicleRead
from app.services.vehicles import VehicleNotFoundError, VehicleService

router = APIRouter(tags=["vehicles"])


def get_vehicle_repository(connection=Depends(get_db_connection)) -> VehicleRepository:
    return VehicleRepository(connection)


def require_driver(
    current_user: AuthenticatedUser = Depends(get_current_user),
    repository: VehicleRepository = Depends(get_vehicle_repository),
) -> tuple[AuthenticatedUser, VehicleRepository]:
    if not repository.is_driver(current_user.user_id):
        raise HTTPException(status_code=403, detail="Driver role is required")
    return current_user, repository


DriverContext = Annotated[
    tuple[AuthenticatedUser, VehicleRepository], Depends(require_driver)
]


@router.post("/vehicles", response_model=VehicleRead, status_code=status.HTTP_201_CREATED)
def create_vehicle(payload: VehicleCreate, context: DriverContext) -> dict:
    user, repository = context
    return VehicleService(repository).create(
        user.user_id, payload.vehicle_model, payload.connector_type
    )


@router.get("/vehicles/mine", response_model=list[VehicleRead])
def list_vehicles(context: DriverContext) -> list[dict]:
    user, repository = context
    return VehicleService(repository).list_owned(user.user_id)


@router.delete("/vehicles/mine/{vehicle_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vehicle(vehicle_id: UUID, context: DriverContext) -> None:
    user, repository = context
    try:
        VehicleService(repository).delete(vehicle_id, user.user_id)
    except (VehicleNotFoundError, RepositoryVehicleNotFoundError) as error:
        raise HTTPException(status_code=404, detail="Vehicle not found") from error
    except VehicleBookingConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
