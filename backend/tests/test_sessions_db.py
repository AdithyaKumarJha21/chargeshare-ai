"""Database proof for simulated charging sessions and ownership."""

import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.rows import dict_row

from app.repositories.sessions import (
    SessionConflictError,
    SessionNotFoundError,
    SessionRepository,
    SessionStateError,
)

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL is not set; session database tests require a scratch database.",
)


def _qualified(schema_name: str, table_name: str) -> sql.Identifier:
    return sql.Identifier(schema_name, table_name)


def _apply_migrations(connection, app_schema: str, auth_schema: str) -> None:
    root = Path(__file__).resolve().parents[2]
    connection.execute(
        sql.SQL("create schema {}").format(sql.Identifier(auth_schema))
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
    for name in (
        "0001_initial_schema.sql",
        "0002_profile_trigger.sql",
        "0003_booking_cancellation.sql",
        "0004_session_policies.sql",
    ):
        migration = (root / "supabase" / "migrations" / name).read_text(
            encoding="utf-8"
        )
        migration = migration.replace("public.", f"{app_schema}.")
        migration = migration.replace("auth.", f"{auth_schema}.")
        migration = migration.replace("to anon, authenticated", "to public")
        migration = migration.replace("to authenticated", "to public")
        connection.execute(migration)


@pytest.fixture
def session_database():
    app_schema = f"test_{uuid4().hex}"
    auth_schema = f"test_auth_{uuid4().hex}"
    with psycopg.connect(TEST_DATABASE_URL, autocommit=True, row_factory=dict_row) as connection:
        try:
            _apply_migrations(connection, app_schema, auth_schema)
            yield connection, SessionRepository(connection, schema=app_schema), app_schema, auth_schema
        finally:
            connection.execute(
                sql.SQL("drop schema if exists {} cascade").format(
                    sql.Identifier(app_schema)
                )
            )
            connection.execute(
                sql.SQL("drop schema if exists {} cascade").format(
                    sql.Identifier(auth_schema)
                )
            )


def _user(connection, auth_schema: str, app_schema: str, is_host: bool) -> str:
    user_id = str(uuid4())
    connection.execute(
        sql.SQL("insert into {} (id) values (%s)").format(
            _qualified(auth_schema, "users")
        ),
        (user_id,),
    )
    connection.execute(
        sql.SQL("""
            update {} set name = %s, is_host = %s, is_driver = true where id = %s
        """).format(_qualified(app_schema, "profiles")),
        (user_id[:8], is_host, user_id),
    )
    return user_id


def _seed(session_database, starts_before_now: bool = True):
    connection, repository, schema, auth_schema = session_database
    host_a = _user(connection, auth_schema, schema, True)
    host_b = _user(connection, auth_schema, schema, True)
    driver_a = _user(connection, auth_schema, schema, False)
    driver_b = _user(connection, auth_schema, schema, False)
    charger_id = str(uuid4())
    vehicle_id = str(uuid4())
    start = datetime.now(timezone.utc) - timedelta(hours=1) if starts_before_now else datetime.now(timezone.utc) + timedelta(hours=1)
    end = start + timedelta(hours=2)
    connection.execute(
        sql.SQL("""
            insert into {} (id, user_id, vehicle_model, connector_type)
            values (%s, %s, 'Simulated EV', 'type2')
        """).format(_qualified(schema, "vehicles")),
        (vehicle_id, driver_a),
    )
    connection.execute(
        sql.SQL("""
            insert into {} (
              id, host_id, title, public_latitude, public_longitude, private_address,
              exact_latitude, exact_longitude, connector_type, power_kw, price_per_hour
            ) values (%s, %s, 'Session charger', 12.97, 77.59, 'Private',
              12.9716, 77.5946, 'type2', 7.2, 200)
        """).format(_qualified(schema, "chargers")),
        (charger_id, host_a),
    )
    booking_id = str(uuid4())
    connection.execute(
        sql.SQL("""
            insert into {} (
              id, driver_id, charger_id, vehicle_id, start_time, end_time,
              status, estimated_cost
            ) values (%s, %s, %s, %s, %s, %s, 'confirmed', 275.00)
        """).format(_qualified(schema, "bookings")),
        (booking_id, driver_a, charger_id, vehicle_id, start, end),
    )
    return (
        connection,
        repository,
        host_a,
        host_b,
        driver_a,
        driver_b,
        UUID(booking_id),
        UUID(charger_id),
        start,
        schema,
    )


def test_driver_can_start_confirmed_booking_after_start(session_database):
    data = _seed(session_database)
    connection, repository, _, _, driver_a, _, booking_id, _, _, _ = data
    session = repository.start_session(driver_a, booking_id, datetime.now(timezone.utc))
    assert session["session_status"] == "running"
    assert connection.execute(
        sql.SQL("select status from {} where id = %s").format(
            _qualified(data[-1], "bookings")
        ),
        (booking_id,),
    ).fetchone()["status"] == "confirmed"


def test_start_before_booking_start_is_rejected(session_database):
    data = _seed(session_database, starts_before_now=False)
    _, repository, _, _, driver_a, _, booking_id, _, _, _ = data
    with pytest.raises(SessionStateError):
        repository.start_session(driver_a, booking_id, datetime.now(timezone.utc))


def test_second_start_is_rejected_by_unique_constraint(session_database):
    data = _seed(session_database)
    _, repository, _, _, driver_a, _, booking_id, _, _, _ = data
    now = datetime.now(timezone.utc)
    repository.start_session(driver_a, booking_id, now)
    with pytest.raises(SessionConflictError):
        repository.start_session(driver_a, booking_id, now)


def test_finish_sets_energy_and_booking_completed(session_database):
    data = _seed(session_database)
    connection, repository, _, _, driver_a, _, booking_id, _, _, schema = data
    started = datetime.now(timezone.utc)
    repository.start_session(driver_a, booking_id, started)
    finished = repository.finish_session(
        booking_id, started + timedelta(minutes=90), driver_a
    )
    assert finished["estimated_energy_kwh"] == Decimal("10.800")
    assert connection.execute(
        sql.SQL("select status from {} where id = %s").format(
            _qualified(schema, "bookings")
        ),
        (booking_id,),
    ).fetchone()["status"] == "completed"


def test_other_driver_cannot_read_or_start(session_database):
    data = _seed(session_database)
    _, repository, _, _, _, driver_b, booking_id, _, _, _ = data
    with pytest.raises(SessionNotFoundError):
        repository.get_session(driver_b, booking_id)
    with pytest.raises(SessionNotFoundError):
        repository.start_session(driver_b, booking_id, datetime.now(timezone.utc))


def test_charger_host_can_read_session(session_database):
    data = _seed(session_database)
    _, repository, host_a, _, driver_a, _, booking_id, _, _, _ = data
    repository.start_session(driver_a, booking_id, datetime.now(timezone.utc))
    assert repository.get_session(host_a, booking_id)["booking_id"] == booking_id


def test_different_host_cannot_read_session(session_database):
    data = _seed(session_database)
    _, repository, _, host_b, driver_a, _, booking_id, _, _, _ = data
    repository.start_session(driver_a, booking_id, datetime.now(timezone.utc))
    with pytest.raises(SessionNotFoundError):
        repository.get_session(host_b, booking_id)


def test_finish_non_running_session_is_rejected(session_database):
    data = _seed(session_database)
    _, repository, _, _, driver_a, _, booking_id, _, _, _ = data
    now = datetime.now(timezone.utc)
    repository.start_session(driver_a, booking_id, now)
    repository.finish_session(booking_id, now + timedelta(minutes=1), driver_a)
    with pytest.raises(SessionStateError):
        repository.finish_session(booking_id, datetime.now(timezone.utc), driver_a)
