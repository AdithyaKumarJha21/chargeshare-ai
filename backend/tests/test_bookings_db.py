"""Database proof for booking availability, conflicts, cancellation, and ownership."""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.rows import dict_row

from app.repositories.bookings import AvailabilityNotFoundError, BookingRepository, BookingNotFoundError
from app.schemas.bookings import BookingCreate
from app.services.bookings import BookingConflictError, BookingService

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL is not set; booking database tests require a scratch database.",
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
    connection.execute(
        sql.SQL("""
            create table {} (
              id uuid primary key,
              raw_user_meta_data jsonb not null default
            """).format(_qualified(auth_schema, "users"))
        + sql.Literal("{}")
        + sql.SQL("::jsonb, email text, phone text)")
    )
    connection.execute(sql.SQL("create schema {}").format(sql.Identifier(app_schema)))
    connection.execute(
        sql.SQL("set search_path to {}, {}").format(
            sql.Identifier(app_schema), sql.Identifier(auth_schema)
        )
    )
    for migration_name in (
        "0001_initial_schema.sql",
        "0002_profile_trigger.sql",
        "0003_booking_cancellation.sql",
        "0004_session_policies.sql",
    ):
        migration = (repository_root / "supabase" / "migrations" / migration_name).read_text(
            encoding="utf-8"
        )
        migration = migration.replace("public.", f"{app_schema}.")
        migration = migration.replace("auth.", f"{auth_schema}.")
        migration = migration.replace("to anon, authenticated", "to public")
        migration = migration.replace("to authenticated", "to public")
        connection.execute(migration)


@pytest.fixture
def booking_database():
    app_schema = f"test_{uuid4().hex}"
    auth_schema = f"test_auth_{uuid4().hex}"
    with psycopg.connect(TEST_DATABASE_URL, autocommit=True, row_factory=dict_row) as connection:
        try:
            _apply_isolated_migrations(connection, app_schema, auth_schema)
            repository = BookingRepository(connection, schema=app_schema)
            yield connection, repository, app_schema, auth_schema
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
        sql.SQL("insert into {} (id) values (%s)").format(
            _qualified(auth_schema, "users")
        ),
        (user_id,),
    )
    return user_id


def _seed(booking_database):
    connection, repository, app_schema, auth_schema = booking_database
    host_a, host_b, driver_a, driver_b = (
        _insert_user(connection, auth_schema) for _ in range(4)
    )
    profiles = _qualified(app_schema, "profiles")
    for user_id, is_host in ((host_a, True), (host_b, True), (driver_a, False), (driver_b, False)):
        connection.execute(
            sql.SQL("""
                update {} set name = %s, is_host = %s, is_driver = true where id = %s
            """).format(profiles),
            (user_id[:8], is_host, user_id),
        )

    charger_id = str(uuid4())
    vehicle_a = str(uuid4())
    vehicle_b = str(uuid4())
    connection.execute(
        sql.SQL("""
            insert into {} (id, user_id, vehicle_model, connector_type)
            values (%s, %s, 'Test EV A', 'type2'), (%s, %s, 'Test EV B', 'type2')
        """).format(_qualified(app_schema, "vehicles")),
        (vehicle_a, driver_a, vehicle_b, driver_b),
    )
    connection.execute(
        sql.SQL("""
            insert into {} (
              id, host_id, title, public_latitude, public_longitude, private_address,
              exact_latitude, exact_longitude, connector_type, power_kw, price_per_hour
            ) values (%s, %s, 'Booking test charger', 12.97, 77.59, 'Private',
              12.9716, 77.5946, 'type2', 7.2, 200)
        """).format(_qualified(app_schema, "chargers")),
        (charger_id, host_a),
    )
    start = datetime(2027, 1, 1, 10, tzinfo=timezone.utc)
    return (
        connection,
        repository,
        BookingService(repository),
        host_a,
        host_b,
        driver_a,
        driver_b,
        UUID(charger_id),
        UUID(vehicle_a),
        UUID(vehicle_b),
        start,
        app_schema,
    )


def _request(charger_id: UUID, vehicle_id: UUID, start: datetime, hours: int = 2) -> BookingCreate:
    return BookingCreate(
        charger_id=charger_id,
        vehicle_id=vehicle_id,
        start_time=start,
        end_time=start + timedelta(hours=hours),
    )


def _slot(connection, schema: str, charger_id: UUID, start: datetime, end: datetime) -> None:
    connection.execute(
        sql.SQL("""
            insert into {} (charger_id, start_time, end_time) values (%s, %s, %s)
        """).format(_qualified(schema, "availability_slots")),
        (charger_id, start, end),
    )


def test_booking_outside_slot_is_rejected(booking_database):
    data = _seed(booking_database)
    connection, _, service, _, _, driver_a, _, charger_id, vehicle_a, _, start, schema = data
    _slot(connection, schema, charger_id, start + timedelta(hours=1), start + timedelta(hours=3))
    with pytest.raises(AvailabilityNotFoundError):
        service.create_booking(driver_a, _request(charger_id, vehicle_a, start))


def test_booking_exactly_filling_slot_is_accepted(booking_database):
    data = _seed(booking_database)
    connection, _, service, _, _, driver_a, _, charger_id, vehicle_a, _, start, schema = data
    _slot(connection, schema, charger_id, start, start + timedelta(hours=2))
    booking = service.create_booking(driver_a, _request(charger_id, vehicle_a, start))
    assert booking["status"] == "pending"


def test_overlapping_confirmed_booking_raises_conflict(booking_database):
    data = _seed(booking_database)
    connection, _, service, host_a, _, driver_a, _, charger_id, vehicle_a, _, start, schema = data
    _slot(connection, schema, charger_id, start, start + timedelta(hours=4))
    first = service.create_booking(driver_a, _request(charger_id, vehicle_a, start))
    service.accept_booking(first["id"], host_a)
    with pytest.raises(BookingConflictError, match="overlaps an existing booking"):
        service.create_booking(driver_a, _request(charger_id, vehicle_a, start + timedelta(hours=1)))


def test_back_to_back_booking_is_accepted(booking_database):
    data = _seed(booking_database)
    connection, _, service, _, _, driver_a, _, charger_id, vehicle_a, _, start, schema = data
    _slot(connection, schema, charger_id, start, start + timedelta(hours=4))
    service.create_booking(driver_a, _request(charger_id, vehicle_a, start))
    second = service.create_booking(
        driver_a, _request(charger_id, vehicle_a, start + timedelta(hours=2))
    )
    assert second["status"] == "pending"


def test_cancelled_booking_frees_time(booking_database):
    data = _seed(booking_database)
    connection, _, service, _, _, driver_a, _, charger_id, vehicle_a, _, start, schema = data
    _slot(connection, schema, charger_id, start, start + timedelta(hours=2))
    first = service.create_booking(driver_a, _request(charger_id, vehicle_a, start))
    service.cancel_booking(first["id"], driver_a)
    replacement = service.create_booking(driver_a, _request(charger_id, vehicle_a, start))
    assert replacement["status"] == "pending"


def test_driver_cannot_cancel_another_drivers_booking(booking_database):
    data = _seed(booking_database)
    connection, _, service, _, _, driver_a, driver_b, charger_id, vehicle_a, _, start, schema = data
    _slot(connection, schema, charger_id, start, start + timedelta(hours=2))
    booking = service.create_booking(driver_a, _request(charger_id, vehicle_a, start))
    with pytest.raises(BookingNotFoundError):
        service.cancel_booking(booking["id"], driver_b)


def test_host_cannot_accept_another_hosts_booking(booking_database):
    data = _seed(booking_database)
    connection, _, service, _, host_b, driver_a, _, charger_id, vehicle_a, _, start, schema = data
    _slot(connection, schema, charger_id, start, start + timedelta(hours=2))
    booking = service.create_booking(driver_a, _request(charger_id, vehicle_a, start))
    with pytest.raises(BookingNotFoundError):
        service.accept_booking(booking["id"], host_b)
