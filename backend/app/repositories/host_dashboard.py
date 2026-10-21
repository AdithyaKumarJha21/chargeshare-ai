from datetime import datetime
from typing import Any

from psycopg import sql

from app.repositories.chargers import OWNER_COLUMNS
from app.repositories.bookings import BookingRepository


class HostDashboardRepository:
    def __init__(self, connection: Any, schema: str = "public"):
        self.connection = connection
        self.schema = schema

    def _table(self, name: str) -> sql.Identifier:
        return sql.Identifier(self.schema, name)

    def is_host(self, host_id: str) -> bool:
        row = self.connection.execute(
            sql.SQL("select is_host from {} where id = %s").format(
                self._table("profiles")
            ),
            (host_id,),
        ).fetchone()
        return bool(row and row["is_host"])

    def list_chargers(self, host_id: str) -> list[dict]:
        return self.connection.execute(
            sql.SQL("""
                select {} from {} c
                where c.host_id = %s
                order by c.created_at desc
            """).format(
                sql.SQL(OWNER_COLUMNS), self._table("chargers")
            ),
            (host_id,),
        ).fetchall()

    def list_upcoming(self, host_id: str, now: datetime) -> list[dict]:
        return self._list_bookings(
            """
            and b.start_time > %s
            and b.status in ('pending', 'confirmed')
            """,
            (host_id, now),
        )

    def list_history(self, host_id: str) -> list[dict]:
        return self._list_bookings(
            "and b.status in ('completed', 'cancelled', 'rejected')",
            (host_id,),
        )

    def completed_costs(self, host_id: str) -> list[dict]:
        return self.connection.execute(
            sql.SQL("""
                select b.estimated_cost
                from {} b
                join {} c on c.id = b.charger_id
                where c.host_id = %s
                  and b.status = 'completed'
            """).format(self._table("bookings"), self._table("chargers")),
            (host_id,),
        ).fetchall()

    def _list_bookings(self, condition: str, parameters: tuple) -> list[dict]:
        columns = ", ".join(
            f"b.{column.strip()}"
            for column in BookingRepository.BOOKING_COLUMNS.split(",")
        )
        return self.connection.execute(
            sql.SQL("""
                select {columns}
                from {bookings} b
                join {chargers} c on c.id = b.charger_id
                where c.host_id = %s
                {condition}
                order by b.start_time asc
            """).format(
                columns=sql.SQL(columns),
                bookings=self._table("bookings"),
                chargers=self._table("chargers"),
                condition=sql.SQL(condition),
            ),
            parameters,
        ).fetchall()
