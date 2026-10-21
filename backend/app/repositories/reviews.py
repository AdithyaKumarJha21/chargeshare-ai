from typing import Any
from uuid import UUID

from psycopg import sql
from psycopg.errors import UniqueViolation


class ReviewNotFoundError(LookupError):
    pass


class ReviewConflictError(RuntimeError):
    pass


class ReviewRepository:
    REVIEW_COLUMNS = "id, booking_id, reviewer_id, rating, comment, created_at"

    def __init__(self, connection: Any, schema: str = "public"):
        self.connection = connection
        self.schema = schema

    def _table(self, name: str) -> sql.Identifier:
        return sql.Identifier(self.schema, name)

    def create_review(
        self, driver_id: str, booking_id: UUID, rating: int, comment: str | None
    ) -> dict | None:
        try:
            return self.connection.execute(
                sql.SQL("""
                    insert into {reviews} (booking_id, reviewer_id, rating, comment)
                    select b.id, b.driver_id, %s, %s
                    from {bookings} b
                    where b.id = %s
                      and b.driver_id = %s
                      and b.status = 'completed'
                    returning {columns}
                """).format(
                    reviews=self._table("reviews"),
                    bookings=self._table("bookings"),
                    columns=sql.SQL(self.REVIEW_COLUMNS),
                ),
                (rating, comment, booking_id, driver_id),
            ).fetchone()
        except UniqueViolation as error:
            raise ReviewConflictError("A review already exists for this booking") from error

    def booking_status_for_driver(self, driver_id: str, booking_id: UUID) -> str | None:
        row = self.connection.execute(
            sql.SQL("""
                select status from {} where id = %s and driver_id = %s
            """).format(self._table("bookings")),
            (booking_id, driver_id),
        ).fetchone()
        return None if row is None else row["status"]
