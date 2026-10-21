from typing import Any
from uuid import UUID

from psycopg import sql


class ReportRepository:
    REPORT_COLUMNS = "id, reporter_id, charger_id, booking_id, reason, status, created_at"

    def __init__(self, connection: Any, schema: str = "public"):
        self.connection = connection
        self.schema = schema

    def _table(self, name: str) -> sql.Identifier:
        return sql.Identifier(self.schema, name)

    def create_report(
        self,
        reporter_id: str,
        booking_id: UUID | None,
        charger_id: UUID | None,
        reason: str,
    ) -> dict | None:
        if booking_id is not None:
            return self.connection.execute(
                sql.SQL("""
                    insert into {reports}
                        (reporter_id, charger_id, booking_id, reason)
                    select %s::uuid, b.charger_id, b.id, %s::text
                    from {bookings} b
                    where b.id = %s::uuid
                      and b.driver_id = %s::uuid
                      and (%s::uuid is null or b.charger_id = %s::uuid)
                    returning {columns}
                """).format(
                    reports=self._table("reports"),
                    bookings=self._table("bookings"),
                    columns=sql.SQL(self.REPORT_COLUMNS),
                ),
                (reporter_id, reason, booking_id, reporter_id, charger_id, charger_id),
            ).fetchone()
        return self.connection.execute(
            sql.SQL("""
                insert into {reports} (reporter_id, charger_id, reason)
                select %s::uuid, c.id, %s::text
                from {chargers} c
                where c.id = %s::uuid
                  and (
                    c.host_id = %s::uuid
                    or exists (
                        select 1 from {bookings} b
                        where b.charger_id = c.id and b.driver_id = %s::uuid
                    )
                  )
                returning {columns}
            """).format(
                reports=self._table("reports"),
                chargers=self._table("chargers"),
                bookings=self._table("bookings"),
                columns=sql.SQL(self.REPORT_COLUMNS),
            ),
            (reporter_id, reason, charger_id, reporter_id, reporter_id),
        ).fetchone()

    def list_for_reporter(self, reporter_id: str) -> list[dict]:
        return self.connection.execute(
            sql.SQL("""
                select {} from {} where reporter_id = %s order by created_at desc
            """).format(
                sql.SQL(self.REPORT_COLUMNS), self._table("reports")
            ),
            (reporter_id,),
        ).fetchall()

    def booking_charger(self, booking_id: UUID) -> UUID | None:
        row = self.connection.execute(
            sql.SQL("select charger_id from {} where id = %s").format(
                self._table("bookings")
            ),
            (booking_id,),
        ).fetchone()
        return None if row is None else row["charger_id"]
