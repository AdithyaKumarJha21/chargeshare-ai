from uuid import UUID

from app.repositories.reviews import (
    ReviewConflictError,
    ReviewNotFoundError,
    ReviewRepository,
)


class ReviewService:
    def __init__(self, repository: ReviewRepository):
        self.repository = repository

    def create_review(
        self, driver_id: str, booking_id: UUID, rating: int, comment: str | None
    ) -> dict:
        review = self.repository.create_review(driver_id, booking_id, rating, comment)
        if review is not None:
            return review
        status = self.repository.booking_status_for_driver(driver_id, booking_id)
        if status is None:
            raise ReviewNotFoundError("Booking not found")
        raise ReviewConflictError("A review requires a completed booking")
