from datetime import datetime
from typing import Any
from uuid import UUID

from psycopg import sql
from psycopg.errors import UniqueViolation

from app.simulation import simulated_energy_kwh


class SessionNotFoundError(LookupError):
    pass


class SessionConflictError(RuntimeError):
    pass


class SessionStateError(RuntimeError):
    pass


class SessionNotStartedError(RuntimeError):
    pass


class SessionRepository:
    SESSION_COLUMNS = """
        s.id, s.booking_id, s.started_at, s.ended_at, s.estimated_energy_kwh,
        s.session_status, s.created_at, b.estimated_cost
    """

    def __init__(self, connection: Any, schema: str = "public"):
        self.connection = connection
        self.schema = schema

    def _table(self, table_name: str) -> sql.Identifier:
        return sql.Identifier(self.schema, table_name)

    def start_session(self, driver_id: str, booking_id: UUID, now: datetime) -> dict:
        with self.connection.transaction():
            booking = self.connection.execute(
                sql.SQL("""
                    select id, start_time
                    from {}
                    where id = %s and driver_id = %s and status = 'confirmed'
                    for update
                """).format(self._table("bookings")),
                (booking_id, driver_id),
            ).fetchone()
            if booking is None:
                raise SessionNotFoundError("Booking not found")
            if now < booking["start_time"]:
                raise SessionStateError("The booking has not started")
            try:
                session = self.connection.execute(
                    sql.SQL("""
                        insert into {} (booking_id, started_at, session_status)
                        values (%s, %s, 'running')
                        returning id, booking_id, started_at, ended_at,
                                  estimated_energy_kwh, session_status, created_at
                    """).format(self._table("charging_sessions")),
                    (booking_id, now),
                ).fetchone()
            except UniqueViolation as error:
                raise SessionConflictError(
                    "A session already exists for this booking"
                ) from error
            return {
                **session,
                "estimated_cost": self._booking_cost(booking_id),
            }

    def finish_session(self, booking_id: UUID, now: datetime, actor_id: str) -> dict:
        with self.connection.transaction():
            session = self.connection.execute(
                sql.SQL("""
                    select {columns}, c.power_kw
                    from {} s
                    join {} b on b.id = s.booking_id
                    join {} c on c.id = b.charger_id
                    where s.booking_id = %s
                      and (b.driver_id = %s or c.host_id = %s)
                    for update of s, b
                """).format(
                    self._table("charging_sessions"),
                    self._table("bookings"),
                    self._table("chargers"),
                    columns=sql.SQL(self.SESSION_COLUMNS),
                ),
                (booking_id, actor_id, actor_id),
            ).fetchone()
            if session is None:
                raise SessionNotFoundError("Session not found")
            if session["session_status"] != "running":
                raise SessionStateError("Session is not running")
            if now <= session["started_at"]:
                raise SessionNotStartedError("Session must run before it can finish")

            duration_hours = (now - session["started_at"]).total_seconds() / 3600
            energy = simulated_energy_kwh(session["power_kw"], duration_hours)
            finished = self.connection.execute(
                sql.SQL("""
                    update {} 
                    set ended_at = %s, session_status = 'finished',
                        estimated_energy_kwh = %s
                    where booking_id = %s and session_status = 'running'
                    returning id, booking_id, started_at, ended_at,
                              estimated_energy_kwh, session_status, created_at
                """).format(self._table("charging_sessions")),
                (now, energy, booking_id),
            ).fetchone()
            if finished is None:
                raise SessionStateError("Session is not running")
            self._complete_booking(booking_id)
            return {
                **finished,
                "estimated_cost": session["estimated_cost"],
            }

    def get_session(self, actor_id: str, booking_id: UUID) -> dict:
        session = self.connection.execute(
            sql.SQL("""
                select {columns}
                from {} s
                join {} b on b.id = s.booking_id
                join {} c on c.id = b.charger_id
                where s.booking_id = %s
                  and (b.driver_id = %s or c.host_id = %s)
            """).format(
                self._table("charging_sessions"),
                self._table("bookings"),
                self._table("chargers"),
                columns=sql.SQL(self.SESSION_COLUMNS),
            ),
            (booking_id, actor_id, actor_id),
        ).fetchone()
        if session is None:
            raise SessionNotFoundError("Session not found")
        return session

    def _complete_booking(self, booking_id: UUID) -> None:
        completed = self.connection.execute(
            sql.SQL("""
                update {} set status = 'completed'
                where id = %s and status = 'confirmed'
                returning id
            """).format(self._table("bookings")),
            (booking_id,),
        ).fetchone()
        if completed is None:
            raise SessionStateError("Booking is not confirmed")

    def _booking_cost(self, booking_id: UUID):
        row = self.connection.execute(
            sql.SQL("select estimated_cost from {} where id = %s").format(
                self._table("bookings")
            ),
            (booking_id,),
        ).fetchone()
        return row["estimated_cost"]
