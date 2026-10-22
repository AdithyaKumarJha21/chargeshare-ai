from typing import Any
from uuid import UUID

from psycopg import sql


class SlotNotFoundError(LookupError):
    pass


class SlotOverlapError(RuntimeError):
    pass


class SlotBookingConflictError(RuntimeError):
    pass


class AvailabilityRepository:
    COLUMNS = "id, charger_id, start_time, end_time, created_at"

    def __init__(self, connection: Any, schema: str = "public"):
        self.connection = connection
        self.schema = schema

    def _table(self, name: str) -> sql.Identifier:
        return sql.Identifier(self.schema, name)

    def is_host(self, user_id: str) -> bool:
        row = self.connection.execute(
            sql.SQL("select is_host from {} where id = %s").format(
                self._table("profiles")
            ),
            (user_id,),
        ).fetchone()
        return bool(row and row["is_host"])

    def is_driver(self, user_id: str) -> bool:
        row = self.connection.execute(
            sql.SQL("select is_driver from {} where id = %s").format(
                self._table("profiles")
            ),
            (user_id,),
        ).fetchone()
        return bool(row and row["is_driver"])

    def list_public(self, charger_id: UUID, start_time, end_time) -> list[dict] | None:
        charger = self.connection.execute(
            sql.SQL("select 1 from {} where id = %s and status = 'active'").format(
                self._table("chargers")
            ),
            (charger_id,),
        ).fetchone()
        if charger is None:
            return None
        return self.connection.execute(
            sql.SQL("""
                select s.start_time, s.end_time
                from {slots} s
                join {chargers} c on c.id = s.charger_id
                where s.charger_id = %s
                  and c.status = 'active'
                  and s.start_time < %s
                  and s.end_time > %s
                order by s.start_time
            """).format(
                slots=self._table("availability_slots"),
                chargers=self._table("chargers"),
            ),
            (charger_id, end_time, start_time),
        ).fetchall()

    def _owned_charger(self, charger_id: UUID, host_id: str) -> bool:
        row = self.connection.execute(
            sql.SQL("""
                select 1 from {chargers} c
                join {profiles} p on p.id = c.host_id
                where c.id = %s and c.host_id = %s and p.is_host = true
            """).format(
                chargers=self._table("chargers"), profiles=self._table("profiles")
            ),
            (charger_id, host_id),
        ).fetchone()
        return row is not None

    def create(self, charger_id: UUID, host_id: str, start_time, end_time) -> dict:
        with self.connection.transaction():
            if not self._owned_charger(charger_id, host_id):
                raise SlotNotFoundError("Charger not found")
            overlap = self.connection.execute(
                sql.SQL("""
                    select 1 from {slots}
                    where charger_id = %s
                      and start_time < %s
                      and end_time > %s
                    limit 1
                """).format(slots=self._table("availability_slots")),
                (charger_id, end_time, start_time),
            ).fetchone()
            if overlap is not None:
                raise SlotOverlapError("Availability slot overlaps an existing slot")
            return self.connection.execute(
                sql.SQL("""
                    insert into {slots} (charger_id, start_time, end_time)
                    values (%s, %s, %s)
                    returning {columns}
                """).format(
                    slots=self._table("availability_slots"),
                    columns=sql.SQL(self.COLUMNS),
                ),
                (charger_id, start_time, end_time),
            ).fetchone()

    def list_owned(self, charger_id: UUID, host_id: str) -> list[dict] | None:
        if not self._owned_charger(charger_id, host_id):
            return None
        return self.connection.execute(
            sql.SQL("""
                select {columns} from {slots}
                where charger_id = %s
                order by start_time
            """).format(
                columns=sql.SQL(self.COLUMNS), slots=self._table("availability_slots")
            ),
            (charger_id,),
        ).fetchall()

    def delete(self, charger_id: UUID, slot_id: UUID, host_id: str) -> None:
        with self.connection.transaction():
            slot = self.connection.execute(
                sql.SQL("""
                    select s.id, s.start_time, s.end_time from {slots} s
                    join {chargers} c on c.id = s.charger_id
                    join {profiles} p on p.id = c.host_id
                    where s.id = %s and s.charger_id = %s
                      and c.host_id = %s and p.is_host = true
                """).format(
                    slots=self._table("availability_slots"),
                    chargers=self._table("chargers"),
                    profiles=self._table("profiles"),
                ),
                (slot_id, charger_id, host_id),
            ).fetchone()
            if slot is None:
                raise SlotNotFoundError("Slot not found")
            stranded = self.connection.execute(
                sql.SQL("""
                    select 1
                    from {bookings} b
                    where b.charger_id = %s::uuid
                      and b.status in ('pending', 'confirmed')
                      and b.start_time >= %s::timestamptz
                      and b.end_time <= %s::timestamptz
                      and not exists (
                        select 1 from {slots} remaining
                        where remaining.charger_id = b.charger_id
                          and remaining.id <> %s::uuid
                          and remaining.start_time <= b.start_time
                          and remaining.end_time >= b.end_time
                      )
                    limit 1
                """).format(
                    bookings=self._table("bookings"),
                    slots=self._table("availability_slots"),
                ),
                (charger_id, slot["start_time"], slot["end_time"], slot_id),
            ).fetchone()
            if stranded is not None:
                raise SlotBookingConflictError(
                    "Cannot delete a slot that covers an active booking"
                )
            self.connection.execute(
                sql.SQL("""
                    delete from {slots} s
                    using {chargers} c
                    where s.id = %s and s.charger_id = %s
                      and c.id = s.charger_id and c.host_id = %s
                """).format(
                    slots=self._table("availability_slots"),
                    chargers=self._table("chargers"),
                ),
                (slot_id, charger_id, host_id),
            )
