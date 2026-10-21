from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import AuthenticatedUser, get_current_user
from app.db import get_db_connection
from app.repositories.host_dashboard import HostDashboardRepository
from app.schemas.bookings import BookingRead
from app.schemas.chargers import ChargerOwnerRead
from app.schemas.host_dashboard import HostEarningsRead
from app.services.host_dashboard import HostDashboardService

router = APIRouter(prefix="/host", tags=["host-dashboard"])


def get_host_dashboard_repository(
    connection=Depends(get_db_connection),
) -> HostDashboardRepository:
    return HostDashboardRepository(connection)


def require_host(
    current_user: AuthenticatedUser = Depends(get_current_user),
    repository: HostDashboardRepository = Depends(get_host_dashboard_repository),
) -> tuple[AuthenticatedUser, HostDashboardRepository]:
    if not repository.is_host(current_user.user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Host role is required",
        )
    return current_user, repository


HostContext = Annotated[
    tuple[AuthenticatedUser, HostDashboardRepository], Depends(require_host)
]


@router.get("/chargers", response_model=list[ChargerOwnerRead])
def list_host_chargers(context: HostContext) -> list[dict]:
    user, repository = context
    return repository.list_chargers(user.user_id)


@router.get("/bookings/upcoming", response_model=list[BookingRead])
def list_upcoming_bookings(context: HostContext) -> list[dict]:
    user, repository = context
    return repository.list_upcoming(user.user_id, datetime.now(timezone.utc))


@router.get("/bookings/history", response_model=list[BookingRead])
def list_booking_history(context: HostContext) -> list[dict]:
    user, repository = context
    return repository.list_history(user.user_id)


@router.get("/earnings", response_model=HostEarningsRead)
def get_host_earnings(context: HostContext) -> dict:
    user, repository = context
    service = HostDashboardService(repository)
    return service.earnings(user.user_id)
