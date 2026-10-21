from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import AuthenticatedUser, get_current_user
from app.db import get_db_connection
from app.repositories.sessions import (
    SessionConflictError,
    SessionNotFoundError,
    SessionNotStartedError,
    SessionRepository,
    SessionStateError,
)
from app.schemas.sessions import SessionRead
from app.services.sessions import SessionService

router = APIRouter(tags=["sessions"])


def get_session_repository(connection=Depends(get_db_connection)) -> SessionRepository:
    return SessionRepository(connection)


def get_session_service(
    repository: SessionRepository = Depends(get_session_repository),
) -> SessionService:
    return SessionService(repository)


SessionServiceDependency = Annotated[SessionService, Depends(get_session_service)]


def _error_response(error: Exception) -> HTTPException:
    if isinstance(error, SessionNotFoundError):
        return HTTPException(status_code=404, detail="Session not found")
    if isinstance(error, SessionConflictError):
        return HTTPException(status_code=409, detail=str(error))
    if isinstance(error, SessionStateError):
        return HTTPException(status_code=409, detail=str(error))
    if isinstance(error, SessionNotStartedError):
        return HTTPException(status_code=400, detail=str(error))
    raise error


@router.post(
    "/bookings/{booking_id}/session/start",
    response_model=SessionRead,
    status_code=status.HTTP_201_CREATED,
)
def start_session(
    booking_id: UUID,
    service: SessionServiceDependency,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        return service.start_session(
            current_user.user_id, booking_id, datetime.now(timezone.utc)
        )
    except (
        SessionConflictError,
        SessionNotFoundError,
        SessionNotStartedError,
        SessionStateError,
    ) as error:
        raise _error_response(error) from error


@router.post(
    "/bookings/{booking_id}/session/finish",
    response_model=SessionRead,
)
def finish_session(
    booking_id: UUID,
    service: SessionServiceDependency,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        return service.finish_session(
            current_user.user_id, booking_id, datetime.now(timezone.utc)
        )
    except (
        SessionConflictError,
        SessionNotFoundError,
        SessionNotStartedError,
        SessionStateError,
    ) as error:
        raise _error_response(error) from error


@router.get("/bookings/{booking_id}/session", response_model=SessionRead)
def get_session(
    booking_id: UUID,
    service: SessionServiceDependency,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        return service.get_session(current_user.user_id, booking_id)
    except SessionNotFoundError as error:
        raise _error_response(error) from error
