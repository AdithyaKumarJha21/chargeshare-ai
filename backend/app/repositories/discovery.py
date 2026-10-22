from math import cos, radians
from typing import Any

from psycopg import sql

from app.matching.models import CandidateCharger, SearchRequest


class DiscoveryRepository:
    """Read only public charger data; private charger columns are never selected."""

    def __init__(self, connection: Any, schema: str = "public"):
        self.connection = connection
        self.schema = schema

    def _table(self, table_name: str) -> sql.Identifier:
        return sql.Identifier(self.schema, table_name)

    def is_driver(self, user_id: str) -> bool:
        row = self.connection.execute(
            sql.SQL("select is_driver from {} where id = %s").format(
                self._table("profiles")
            ),
            (user_id,),
        ).fetchone()
        return bool(row and row["is_driver"])

    def get_public(self, charger_id) -> dict | None:
        return self.connection.execute(
            sql.SQL("""
                select id, title, description, public_latitude, public_longitude,
                       connector_type, power_kw, price_per_hour, currency,
                       verification_status, 'active' as status
                from {}
                where id = %s
            """).format(self._table("chargers_public")),
            (charger_id,),
        ).fetchone()

    def search(self, request: SearchRequest) -> list[CandidateCharger]:
        latitude_delta = request.radius_km / 111.0
        longitude_delta = request.radius_km / max(111.0 * abs(cos(radians(request.lat))), 0.01)
        availability_sql = sql.SQL("""
            exists (
              select 1 from {} slot
              where slot.charger_id = charger.id
                and slot.start_time <= %s and slot.end_time >= %s
            )
        """).format(self._table("availability_slots"))
        overlap_sql = sql.SQL("""
            exists (
              select 1 from {} booking
              where booking.charger_id = charger.id
                and booking.status in ('pending', 'confirmed')
                and booking.start_time < %s and booking.end_time > %s
            )
        """).format(self._table("bookings"))
        window_parameters = (
            request.start_time,
            request.end_time,
            request.end_time,
            request.start_time,
        )

        query = sql.SQL("""
            select
              charger.id,
              charger.title,
              charger.description,
              charger.public_latitude,
              charger.public_longitude,
              charger.connector_type,
              charger.power_kw,
              charger.price_per_hour,
              charger.currency,
              charger.verification_status,
              'active' as status,
              {availability_sql} as available_slot_covers_window,
              {overlap_sql} as has_overlapping_booking
            from {chargers_public} as charger
            where charger.public_latitude between %s and %s
              and charger.public_longitude between %s and %s
        """).format(
            availability_sql=availability_sql,
            overlap_sql=overlap_sql,
            chargers_public=self._table("chargers_public"),
        )
        bounding_box_parameters = (
            request.lat - latitude_delta,
            request.lat + latitude_delta,
            request.lng - longitude_delta,
            request.lng + longitude_delta,
        )
        rows = self.connection.execute(query, (*window_parameters, *bounding_box_parameters)).fetchall()
        return [self._candidate_from_row(row) for row in rows]

    @staticmethod
    def _candidate_from_row(row: dict[str, Any]) -> CandidateCharger:
        """Normalize psycopg UUID, Decimal, and boolean values for the public model."""
        return CandidateCharger(
            id=str(row["id"]),
            title=str(row["title"]),
            description=None if row["description"] is None else str(row["description"]),
            public_latitude=float(row["public_latitude"]),
            public_longitude=float(row["public_longitude"]),
            connector_type=str(row["connector_type"]),
            power_kw=float(row["power_kw"]),
            price_per_hour=float(row["price_per_hour"]),
            currency=str(row["currency"]),
            verification_status=str(row["verification_status"]),
            status=str(row["status"]),
            available_slot_covers_window=bool(row["available_slot_covers_window"]),
            has_overlapping_booking=bool(row["has_overlapping_booking"]),
        )
