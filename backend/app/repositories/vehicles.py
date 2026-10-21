from typing import Any
from uuid import UUID

from psycopg import sql


class VehicleBookingConflictError(RuntimeError):
    pass


class VehicleRepository:
    COLUMNS = "id, user_id, vehicle_model, connector_type, created_at"

    def __init__(self, connection: Any, schema: str = "public"):
        self.connection = connection
        self.schema = schema

    def _table(self, name: str) -> sql.Identifier:
        return sql.Identifier(self.schema, name)

    def is_driver(self, user_id: str) -> bool:
        row = self.connection.execute(
            sql.SQL("select is_driver from {} where id = %s").format(
                self._table("profiles")
            ),
            (user_id,),
        ).fetchone()
        return bool(row and row["is_driver"])

    def create(self, user_id: str, vehicle_model: str, connector_type: str) -> dict | None:
        return self.connection.execute(
            sql.SQL("""
                insert into {vehicles} (user_id, vehicle_model, connector_type)
                select %s, %s, %s
                from {profiles}
                where id = %s and is_driver = true
                returning {columns}
            """).format(
                vehicles=self._table("vehicles"),
                profiles=self._table("profiles"),
                columns=sql.SQL(self.COLUMNS),
            ),
            (user_id, vehicle_model, connector_type, user_id),
        ).fetchone()

    def list_owned(self, user_id: str) -> list[dict]:
        return self.connection.execute(
            sql.SQL("""
                select {columns} from {vehicles}
                where user_id = %s
                order by created_at desc
            """).format(
                columns=sql.SQL(self.COLUMNS), vehicles=self._table("vehicles")
            ),
            (user_id,),
        ).fetchall()

    def delete_owned(self, vehicle_id: UUID, user_id: str) -> None:
        with self.connection.transaction():
            vehicle = self.connection.execute(
                sql.SQL("select 1 from {} where id = %s and user_id = %s").format(
                    self._table("vehicles")
                ),
                (vehicle_id, user_id),
            ).fetchone()
            if vehicle is None:
                raise VehicleNotFoundError("Vehicle not found")
            booking = self.connection.execute(
                sql.SQL("""
                    select 1 from {} where vehicle_id = %s
                    and status in ('pending', 'confirmed') limit 1
                """).format(self._table("bookings")),
                (vehicle_id,),
            ).fetchone()
            if booking is not None:
                raise VehicleBookingConflictError(
                    "Vehicle has an active booking"
                )
            self.connection.execute(
                sql.SQL("delete from {} where id = %s and user_id = %s").format(
                    self._table("vehicles")
                ),
                (vehicle_id, user_id),
            )


class VehicleNotFoundError(LookupError):
    pass
