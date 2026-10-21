from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth import AuthenticatedUser, get_current_user
from app.db import get_db_connection
from app.repositories.reviews import (
    ReviewConflictError,
    ReviewNotFoundError,
    ReviewRepository,
)
from app.schemas.reviews import ReviewCreate, ReviewRead
from app.services.reviews import ReviewService

router = APIRouter(tags=["reviews"])


def get_review_repository(connection=Depends(get_db_connection)) -> ReviewRepository:
    return ReviewRepository(connection)


def get_review_service(
    repository: ReviewRepository = Depends(get_review_repository),
) -> ReviewService:
    return ReviewService(repository)


ReviewServiceDependency = Annotated[ReviewService, Depends(get_review_service)]


@router.post(
    "/bookings/{booking_id}/review",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED,
)
def create_review(
    booking_id: UUID,
    payload: ReviewCreate,
    service: ReviewServiceDependency,
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict:
    try:
        return service.create_review(
            current_user.user_id, booking_id, payload.rating, payload.comment
        )
    except ReviewNotFoundError as error:
        raise HTTPException(status_code=404, detail="Booking not found") from error
    except ReviewConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
