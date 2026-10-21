"""Database proof for host dashboard ownership and simulated earnings."""

import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.rows import dict_row

from app.repositories.host_dashboard import HostDashboardRepository
from app.services.host_dashboard import HostDashboardService

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL is not set; dashboard database tests require a scratch database.",
)


def ident(schema, table):
    return sql.Identifier(schema, table)


@pytest.fixture
def database():
    schema = f"test_{uuid4().hex}"
    auth_schema = f"test_auth_{uuid4().hex}"
    root = Path(__file__).resolve().parents[2]
    with psycopg.connect(TEST_DATABASE_URL, autocommit=True, row_factory=dict_row) as connection:
        try:
            connection.execute(sql.SQL("create schema {}").format(sql.Identifier(auth_schema)))
            connection.execute(sql.SQL("""
                create function {}.uid() returns uuid language sql stable as $function$
                select current_setting('request.jwt.claim.sub', true)::uuid $function$
            """).format(sql.Identifier(auth_schema)))
            connection.execute(
                sql.SQL("create table {} (id uuid primary key, raw_user_meta_data jsonb not null default ").format(
                    ident(auth_schema, "users")
                ) + sql.Literal("{}") + sql.SQL("::jsonb, email text, phone text)")
            )
            connection.execute(sql.SQL("create schema {}").format(sql.Identifier(schema)))
            connection.execute(sql.SQL("set search_path to {}, {}").format(
                sql.Identifier(schema), sql.Identifier(auth_schema)
            ))
            for name in ("0001_initial_schema.sql", "0002_profile_trigger.sql",
                         "0003_booking_cancellation.sql", "0004_session_policies.sql"):
                migration = (root / "supabase" / "migrations" / name).read_text(encoding="utf-8")
                migration = migration.replace("public.", f"{schema}.").replace("auth.", f"{auth_schema}.")
                migration = migration.replace("to anon, authenticated", "to public").replace("to authenticated", "to public")
                connection.execute(migration)
            yield connection, schema, auth_schema
        finally:
            connection.execute(sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(schema)))
            connection.execute(sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(auth_schema)))


def test_earnings_only_include_completed_bookings(database):
    connection, schema, auth_schema = database
    host_a, host_b, driver = [str(uuid4()) for _ in range(3)]
    for user_id in (host_a, host_b, driver):
        connection.execute(sql.SQL("insert into {} (id) values (%s)").format(ident(auth_schema, "users")), (user_id,))
    for user_id, is_host in ((host_a, True), (host_b, True), (driver, False)):
        connection.execute(sql.SQL(
            "update {} set name = %s, is_host = %s, is_driver = true where id = %s"
        ).format(ident(schema, "profiles")), (user_id[:8], is_host, user_id))
    charger = str(uuid4())
    vehicle = str(uuid4())
    now = datetime.now(timezone.utc)
    connection.execute(sql.SQL("""
        insert into {} (id, user_id, vehicle_model, connector_type) values (%s, %s, 'EV', 'type2')
    """).format(ident(schema, "vehicles")), (vehicle, driver))
    connection.execute(sql.SQL("""
        insert into {} (id, host_id, title, public_latitude, public_longitude, private_address,
          exact_latitude, exact_longitude, connector_type, power_kw, price_per_hour)
        values (%s, %s, 'A', 12.97, 77.59, 'Private', 12.97, 77.59, 'type2', 7.2, 200)
    """).format(ident(schema, "chargers")), (charger, host_a))
    for status, cost in (("completed", 275), ("pending", 110), ("cancelled", 220)):
        connection.execute(sql.SQL("""
            insert into {} (driver_id, charger_id, vehicle_id, start_time, end_time, status, estimated_cost)
            values (%s, %s, %s, %s, %s, %s, %s)
        """).format(ident(schema, "bookings")), (driver, charger, vehicle, now, now + timedelta(hours=1), status, cost))
    result = HostDashboardService(HostDashboardRepository(connection, schema)).earnings(host_a)
    assert result["eligible_booking_count"] == 1
    assert result["simulated_earnings"] == Decimal("250.00")
