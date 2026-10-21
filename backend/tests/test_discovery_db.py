"""Real PostgreSQL checks for public discovery time-window flags."""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.rows import dict_row

from app.matching.models import SearchRequest
from app.repositories.discovery import DiscoveryRepository

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL is not set; discovery database tests require a scratch database.",
)


def _qualified(schema_name: str, table_name: str) -> sql.Identifier:
    return sql.Identifier(schema_name, table_name)


def _apply_isolated_migrations(connection, app_schema: str, auth_schema: str) -> None:
    repository_root = Path(__file__).resolve().parents[2]
    connection.execute(
        sql.SQL("create schema if not exists {}").format(sql.Identifier(auth_schema))
    )
    connection.execute(
        sql.SQL("""
            create function {}.uid() returns uuid language sql stable as $function$
              select current_setting('request.jwt.claim.sub', true)::uuid
            $function$
            """).format(sql.Identifier(auth_schema))
    )
    auth_users_ddl = (
        sql.SQL("create table {} (id uuid primary key, raw_user_meta_data jsonb not null default ").format(
            _qualified(auth_schema, "users")
        )
        + sql.Literal("{}")
        + sql.SQL("::jsonb, email text, phone text)")
    )
    connection.execute(auth_users_ddl)
    connection.execute(sql.SQL("create schema {}").format(sql.Identifier(app_schema)))
    connection.execute(
        sql.SQL("set search_path to {}, {}").format(
            sql.Identifier(app_schema), sql.Identifier(auth_schema)
        )
    )
    for migration_name in ("0001_initial_schema.sql", "0002_profile_trigger.sql"):
        migration = (repository_root / "supabase" / "migrations" / migration_name).read_text(
            encoding="utf-8"
        )
        migration = migration.replace("public.", f"{app_schema}.")
        migration = migration.replace("auth.", f"{auth_schema}.")
        migration = migration.replace("to anon, authenticated", "to public")
        migration = migration.replace("to authenticated", "to public")
        connection.execute(migration)


@pytest.fixture
def discovery_database():
    app_schema = f"test_{uuid4().hex}"
    auth_schema = f"test_auth_{uuid4().hex}"
    with psycopg.connect(TEST_DATABASE_URL, autocommit=True, row_factory=dict_row) as connection:
        try:
            _apply_isolated_migrations(connection, app_schema, auth_schema)
            yield connection, DiscoveryRepository(connection, schema=app_schema), app_schema, auth_schema
        finally:
            connection.execute(
                sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(app_schema))
            )
            connection.execute(
                sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(auth_schema))
            )


def _insert_user(connection, auth_schema: str) -> str:
    user_id = str(uuid4())
    connection.execute(
        sql.SQL("insert into {} (id) values (%s)").format(_qualified(auth_schema, "users")),
        (user_id,),
    )
    return user_id


def _seed_charger(connection, app_schema: str, auth_schema: str) -> tuple[str, str, str]:
    host_id = _insert_user(connection, auth_schema)
    driver_id = _insert_user(connection, auth_schema)
    charger_id = str(uuid4())
    vehicle_id = str(uuid4())
    connection.execute(
        sql.SQL("update {} set is_host = true where id = %s").format(
            _qualified(app_schema, "profiles")
        ),
        (host_id,),
    )
    connection.execute(
        sql.SQL("insert into {} (id, user_id, vehicle_model, connector_type) values (%s, %s, 'Test EV', 'type2')").format(
            _qualified(app_schema, "vehicles")
        ),
        (vehicle_id, driver_id),
    )
    connection.execute(
        sql.SQL("""
            insert into {} (
              id, host_id, title, public_latitude, public_longitude, private_address,
              exact_latitude, exact_longitude, connector_type, power_kw, price_per_hour
            ) values (%s, %s, 'Public test charger', 12.97, 77.59, 'Private address',
              12.9716, 77.5946, 'type2', 7.2, 200)
            """).format(_qualified(app_schema, "chargers")),
        (charger_id, host_id),
    )
    return charger_id, driver_id, vehicle_id


def _request() -> SearchRequest:
    start = datetime(2026, 1, 1, 10, tzinfo=timezone.utc)
    return SearchRequest(
        lat=12.9716,
        lng=77.5946,
        radius_km=5,
        start_time=start,
        end_time=start + timedelta(hours=2),
    )


def _insert_slot(connection, schema: str, charger_id: str, start: datetime, end: datetime) -> None:
    connection.execute(
        sql.SQL("insert into {} (charger_id, start_time, end_time) values (%s, %s, %s)").format(
            _qualified(schema, "availability_slots")
        ),
        (charger_id, start, end),
    )


def _insert_booking(
    connection, schema: str, driver_id: str, vehicle_id: str, charger_id: str,
    start: datetime, end: datetime, status: str,
) -> None:
    connection.execute(
        sql.SQL("""
            insert into {} (driver_id, charger_id, vehicle_id, start_time, end_time, status)
            values (%s, %s, %s, %s, %s, %s)
            """).format(_qualified(schema, "bookings")),
        (driver_id, charger_id, vehicle_id, start, end, status),
    )


def test_slot_must_fully_cover_window(discovery_database):
    connection, repository, schema, auth_schema = discovery_database
    charger_id, _, _ = _seed_charger(connection, schema, auth_schema)
    request = _request()
    _insert_slot(connection, schema, charger_id, request.start_time - timedelta(hours=1), request.end_time + timedelta(hours=1))
    assert repository.search(request)[0].available_slot_covers_window is True


def test_partially_covering_slot_is_false(discovery_database):
    connection, repository, schema, auth_schema = discovery_database
    charger_id, _, _ = _seed_charger(connection, schema, auth_schema)
    request = _request()
    _insert_slot(connection, schema, charger_id, request.start_time, request.end_time - timedelta(minutes=1))
    assert repository.search(request)[0].available_slot_covers_window is False


def test_confirmed_overlapping_booking_blocks(discovery_database):
    connection, repository, schema, auth_schema = discovery_database
    charger_id, driver_id, vehicle_id = _seed_charger(connection, schema, auth_schema)
    request = _request()
    _insert_slot(connection, schema, charger_id, request.start_time, request.end_time)
    _insert_booking(connection, schema, driver_id, vehicle_id, charger_id, request.start_time + timedelta(minutes=30), request.end_time + timedelta(minutes=30), "confirmed")
    assert repository.search(request)[0].has_overlapping_booking is True


@pytest.mark.parametrize("status", ["cancelled", "rejected"])
def test_cancelled_or_rejected_booking_does_not_block(discovery_database, status):
    connection, repository, schema, auth_schema = discovery_database
    charger_id, driver_id, vehicle_id = _seed_charger(connection, schema, auth_schema)
    request = _request()
    _insert_slot(connection, schema, charger_id, request.start_time, request.end_time)
    _insert_booking(connection, schema, driver_id, vehicle_id, charger_id, request.start_time, request.end_time, status)
    assert repository.search(request)[0].has_overlapping_booking is False


def test_other_charger_and_boundary_booking_do_not_block(discovery_database):
    connection, repository, schema, auth_schema = discovery_database
    charger_id, driver_id, vehicle_id = _seed_charger(connection, schema, auth_schema)
    other_charger_id, _, _ = _seed_charger(connection, schema, auth_schema)
    request = _request()
    _insert_slot(connection, schema, charger_id, request.start_time, request.end_time)
    _insert_booking(connection, schema, driver_id, vehicle_id, other_charger_id, request.start_time, request.end_time, "confirmed")
    _insert_booking(connection, schema, driver_id, vehicle_id, charger_id, request.start_time - timedelta(hours=1), request.start_time, "confirmed")
    result = next(item for item in repository.search(request) if item.id == charger_id)
    assert result.has_overlapping_booking is False
