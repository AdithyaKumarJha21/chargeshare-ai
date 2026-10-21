from typing import Any
from uuid import UUID

from psycopg import sql

OWNER_COLUMNS = """
id, host_id, title, description, public_latitude, public_longitude,
private_address, exact_latitude, exact_longitude, connector_type, power_kw,
price_per_hour, currency, status, verification_status, access_instructions,
created_at, updated_at
"""


class ChargerRepository:
    def __init__(self, connection: Any, schema: str = "public"):
        self.connection = connection
        self.schema = schema

    def _table(self, table_name: str) -> sql.Identifier:
        return sql.Identifier(self.schema, table_name)

    def is_host(self, user_id: str) -> bool:
        query = sql.SQL("select is_host from {} where id = %s").format(
            self._table("profiles")
        )
        profile = self.connection.execute(query, (user_id,)).fetchone()
        return bool(profile and profile["is_host"])

    def create(self, host_id: str, values: dict[str, Any]) -> dict | None:
        query = sql.SQL("""
            insert into {} (
              host_id, title, description, public_latitude, public_longitude,
              private_address, exact_latitude, exact_longitude, connector_type,
              power_kw, price_per_hour, access_instructions, status, verification_status
            )
            select
              %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            from {} as profile
            where profile.id = %s and profile.is_host = true
            returning {}
            """).format(
            self._table("chargers"), self._table("profiles"), sql.SQL(OWNER_COLUMNS)
        )
        charger = self.connection.execute(
            query,
            (
                host_id,
                values["title"],
                values.get("description"),
                values["public_latitude"],
                values["public_longitude"],
                values["private_address"],
                values["exact_latitude"],
                values["exact_longitude"],
                values["connector_type"],
                values["power_kw"],
                values["price_per_hour"],
                values.get("access_instructions"),
                "active",
                "self_reported",
                host_id,
            ),
        ).fetchone()
        self.connection.commit()
        return charger

    def list_owned(self, host_id: str) -> list[dict]:
        query = sql.SQL("""
            select {}
            from {}
            where host_id = %s
              and exists (
                select 1 from {} as profile
                where profile.id = %s and profile.is_host = true
              )
            order by created_at desc
            """).format(
            sql.SQL(OWNER_COLUMNS), self._table("chargers"), self._table("profiles")
        )
        return self.connection.execute(query, (host_id, host_id)).fetchall()

    def get_owned(self, charger_id: UUID, host_id: str) -> dict | None:
        query = sql.SQL("""
            select {}
            from {}
            where id = %s and host_id = %s
              and exists (
                select 1 from {} as profile
                where profile.id = %s and profile.is_host = true
              )
            """).format(
            sql.SQL(OWNER_COLUMNS), self._table("chargers"), self._table("profiles")
        )
        return self.connection.execute(query, (charger_id, host_id, host_id)).fetchone()

    def update_owned(
        self, charger_id: UUID, host_id: str, values: dict[str, Any]
    ) -> dict | None:
        assignments = sql.SQL(", ").join(
            sql.SQL("{} = %s").format(sql.Identifier(column)) for column in values
        )
        query = sql.SQL("""
            update {} as charger
            set {assignments}
            where id = %s and host_id = %s
              and exists (
                select 1 from {} as profile
                where profile.id = %s and profile.is_host = true
              )
            returning {columns}
        """).format(
            self._table("chargers"),
            self._table("profiles"),
            assignments=assignments,
            columns=sql.SQL(OWNER_COLUMNS),
        )
        charger = self.connection.execute(
            query, (*values.values(), charger_id, host_id, host_id)
        ).fetchone()
        self.connection.commit()
        return charger

    def deactivate_owned(self, charger_id: UUID, host_id: str) -> dict | None:
        query = sql.SQL("""
            update {} as charger
            set status = 'inactive'
            where id = %s and host_id = %s
              and exists (
                select 1 from {} as profile
                where profile.id = %s and profile.is_host = true
              )
            returning {}
            """).format(
            self._table("chargers"), self._table("profiles"), sql.SQL(OWNER_COLUMNS)
        )
        charger = self.connection.execute(query, (charger_id, host_id, host_id)).fetchone()
        self.connection.commit()
        return charger
