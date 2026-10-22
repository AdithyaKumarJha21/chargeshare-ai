from typing import Any
from uuid import UUID

from psycopg import sql


class BookingRepository:
    BOOKING_COLUMNS = """
        id, driver_id, charger_id, vehicle_id, start_time, end_time,
        status, estimated_cost, cancellation_fee, created_at, updated_at
    """

    def __init__(self, connection: Any, schema: str = "public"):
        self.connection = connection
        self.schema = schema

    def _table(self, table_name: str) -> sql.Identifier:
        return sql.Identifier(self.schema, table_name)

    def _columns(self) -> sql.Composed:
        return sql.SQL(self.BOOKING_COLUMNS)

    def create_booking(
        self,
        driver_id: str,
        charger_id: UUID,
        vehicle_id: UUID,
        start_time,
        end_time,
        cost_calculator,
    ) -> dict:
        with self.connection.transaction():
            vehicle = self.connection.execute(
                sql.SQL("""
                    select id from {} where id = %s and user_id = %s
                """).format(self._table("vehicles")),
                (vehicle_id, driver_id),
            ).fetchone()
            if vehicle is None:
                raise BookingNotFoundError("Vehicle not found")

            charger = self.connection.execute(
                sql.SQL("""
                    select id, price_per_hour from {}
                    where id = %s and status = 'active'
                """).format(self._table("chargers")),
                (charger_id,),
            ).fetchone()
            if charger is None:
                raise BookingNotFoundError("Charger not found")

            slot = self.connection.execute(
                sql.SQL("""
                    select 1 from {}
                    where charger_id = %s
                      and start_time <= %s
                      and end_time >= %s
                    limit 1
                """).format(self._table("availability_slots")),
                (charger_id, start_time, end_time),
            ).fetchone()
            if slot is None:
                raise AvailabilityNotFoundError(
                    "No availability slot covers the requested window"
                )
            estimate = cost_calculator(
                charger["price_per_hour"], start_time, end_time
            )

            booking = self.connection.execute(
                sql.SQL("""
                    insert into {} (
                        driver_id, charger_id, vehicle_id, start_time, end_time,
                        status, estimated_cost
                    )
                    values (%s, %s, %s, %s, %s, 'pending', %s)
                    returning {}
                """).format(self._table("bookings"), self._columns()),
                (
                    driver_id,
                    charger_id,
                    vehicle_id,
                    start_time,
                    end_time,
                    estimate.total_estimate,
                ),
            ).fetchone()
            return booking

    def list_for_driver(self, driver_id: str) -> list[dict]:
        return self.connection.execute(
            sql.SQL("""
                select {} from {}
                where driver_id = %s
                order by start_time desc
            """).format(self._columns(), self._table("bookings")),
            (driver_id,),
        ).fetchall()

    def list_for_host(self, host_id: str) -> list[dict]:
        return self.connection.execute(
            sql.SQL("""
                select {} from {} b
                join {} c on c.id = b.charger_id
                where c.host_id = %s
                order by b.start_time desc
            """).format(
                self._columns_for_alias("b"),
                self._table("bookings"),
                self._table("chargers"),
            ),
            (host_id,),
        ).fetchall()

    def get_for_driver(self, booking_id: UUID, driver_id: str) -> dict | None:
        return self.connection.execute(
            sql.SQL("""
                select {} from {}
                where id = %s and driver_id = %s
            """).format(self._columns(), self._table("bookings")),
            (booking_id, driver_id),
        ).fetchone()

    def get_for_host(self, booking_id: UUID, host_id: str) -> dict | None:
        return self.connection.execute(
            sql.SQL("""
                select {} from {} b
                join {} c on c.id = b.charger_id
                where b.id = %s and c.host_id = %s
            """).format(
                self._columns_for_alias("b"),
                self._table("bookings"),
                self._table("chargers"),
            ),
            (booking_id, host_id),
        ).fetchone()

    def get_access(self, booking_id: UUID, driver_id: str) -> dict | None:
        return self.connection.execute(
            sql.SQL("""
                select b.id as booking_id, b.status,
                       c.private_address, c.exact_latitude,
                       c.exact_longitude, c.access_instructions
                from {bookings} b
                join {chargers} c on c.id = b.charger_id
                where b.id = %s
                  and b.driver_id = %s
                  and b.status in ('confirmed', 'completed')
            """).format(
                bookings=self._table("bookings"),
                chargers=self._table("chargers"),
            ),
            (booking_id, driver_id),
        ).fetchone()

    def transition_booking(
        self,
        booking_id: UUID,
        actor_id: str,
        new_status: str,
        actor_role: str,
        cancellation_fee_value=None,
    ) -> dict | None:
        transition_sources = {
            ("driver", "cancelled"): ("pending", "confirmed"),
            ("host", "confirmed"): ("pending",),
            ("host", "rejected"): ("pending",),
        }
        try:
            allowed_from = transition_sources[(actor_role, new_status)]
        except KeyError as error:
            raise ValueError("Unsupported booking status transition") from error
        if actor_role == "driver":
            actor_check = sql.SQL("and driver_id = %s")
        elif actor_role == "host":
            actor_check = sql.SQL("""
                and exists (
                    select 1 from {} c
                    where c.id = bookings.charger_id and c.host_id = %s
                )
            """).format(self._table("chargers"))
        else:
            raise ValueError("Unsupported booking actor role")

        fee_assignment = sql.SQL("")
        fee_values: tuple[Any, ...] = ()
        if cancellation_fee_value is not None:
            fee_assignment = sql.SQL(", cancellation_fee = %s")
            fee_values = (cancellation_fee_value,)

        with self.connection.transaction():
            return self.connection.execute(
                sql.SQL("""
                    update {bookings_table} as bookings
                    set status = %s {fee_assignment}
                    where bookings.id = %s
                      and bookings.status = any(%s)
                      {actor_check}
                    returning {columns}
                """).format(
                    bookings_table=self._table("bookings"),
                    columns=self._columns(),
                    fee_assignment=fee_assignment,
                    actor_check=actor_check,
                ),
                (new_status, *fee_values, booking_id, list(allowed_from), actor_id),
            ).fetchone()

    @staticmethod
    def _columns_for_alias(alias: str) -> sql.Composed:
        return sql.SQL(", ").join(
            sql.SQL("{}.{}").format(sql.Identifier(alias), sql.Identifier(column.strip()))
            for column in BookingRepository.BOOKING_COLUMNS.split(",")
        )


class BookingNotFoundError(LookupError):
    pass


class AvailabilityNotFoundError(LookupError):
    pass
