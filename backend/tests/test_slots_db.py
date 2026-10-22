import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.rows import dict_row

from app.repositories.availability import (
    AvailabilityRepository,
    SlotBookingConflictError,
    SlotNotFoundError,
)
from app.repositories.bookings import BookingRepository

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL is not set; slot database tests require a scratch database.",
)


def table(schema, name):
    return sql.Identifier(schema, name)


def apply_schema(connection, schema, auth_schema):
    root = Path(__file__).resolve().parents[2]
    connection.execute(sql.SQL("create schema {}").format(sql.Identifier(auth_schema)))
    connection.execute(sql.SQL("""
        create function {}.uid() returns uuid language sql stable as $function$
        select current_setting('request.jwt.claim.sub', true)::uuid $function$
    """).format(sql.Identifier(auth_schema)))
    connection.execute(
        sql.SQL("create table {} (id uuid primary key, raw_user_meta_data jsonb not null default ").format(
            table(auth_schema, "users")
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
        migration = migration.replace("to anon, authenticated", "to public").replace(
            "to authenticated", "to public"
        )
        connection.execute(migration)


@pytest.fixture
def database():
    schema = f"test_{uuid4().hex}"
    auth_schema = f"test_auth_{uuid4().hex}"
    with psycopg.connect(TEST_DATABASE_URL, autocommit=True, row_factory=dict_row) as connection:
        try:
            apply_schema(connection, schema, auth_schema)
            yield connection, schema, auth_schema
        finally:
            connection.execute(sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(schema)))
            connection.execute(sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(auth_schema)))


def seed(database):
    connection, schema, auth_schema = database
    host_a, host_b, driver = [str(uuid4()) for _ in range(3)]
    for user_id in (host_a, host_b, driver):
        connection.execute(sql.SQL("insert into {} (id) values (%s)").format(table(auth_schema, "users")), (user_id,))
    for user_id, is_host in ((host_a, True), (host_b, True), (driver, False)):
        connection.execute(sql.SQL(
            "update {} set name = %s, is_host = %s, is_driver = true where id = %s"
        ).format(table(schema, "profiles")), (user_id[:8], is_host, user_id))
    charger = connection.execute(sql.SQL("""
        insert into {} (host_id, title, public_latitude, public_longitude, private_address,
          exact_latitude, exact_longitude, connector_type, power_kw, price_per_hour)
        values (%s, 'Test', 1, 1, 'Private', 1, 1, 'type2', 7, 100) returning id
    """).format(table(schema, "chargers")), (host_a,)).fetchone()["id"]
    start = datetime.now(timezone.utc) + timedelta(days=1)
    slot = connection.execute(sql.SQL("""
        insert into {} (charger_id, start_time, end_time)
        values (%s, %s, %s) returning id
    """).format(table(schema, "availability_slots")), (
        charger, start, start + timedelta(hours=2)
    )).fetchone()["id"]
    return connection, schema, host_a, host_b, driver, charger, slot, start


def test_host_cannot_add_slot_to_another_hosts_charger(database):
    connection, schema, _, host_b, _, charger, _, start = seed(database)
    with pytest.raises(SlotNotFoundError):
        AvailabilityRepository(connection, schema).create(
            charger, host_b, start + timedelta(hours=3), start + timedelta(hours=4)
        )


def test_deleting_slot_that_covers_confirmed_booking_is_rejected(database):
    connection, schema, host_a, _, driver, charger, slot, start = seed(database)
    vehicle = connection.execute(sql.SQL("""
        insert into {} (user_id, vehicle_model, connector_type)
        values (%s, 'Test EV', 'type2') returning id
    """).format(table(schema, "vehicles")), (driver,)).fetchone()["id"]
    connection.execute(sql.SQL("""
        insert into {} (driver_id, charger_id, vehicle_id, start_time, end_time, status)
        values (%s, %s, %s, %s, %s, 'confirmed')
    """).format(table(schema, "bookings")), (
        driver, charger, vehicle, start + timedelta(minutes=30), start + timedelta(hours=1)
    ))
    with pytest.raises(SlotBookingConflictError):
        AvailabilityRepository(connection, schema).delete(charger, slot, host_a)


def test_inactive_charger_slots_are_not_driver_visible(database):
    connection, schema, host_a, _, driver, charger, slot, start = seed(database)
    repository = AvailabilityRepository(connection, schema)
    connection.execute(sql.SQL("update {} set status = 'inactive' where id = %s").format(
        table(schema, "chargers")
    ), (charger,))
    assert repository.list_public(
        charger, start, start + timedelta(hours=1)
    ) is None


def test_booking_access_is_driver_only_and_confirmed_only(database):
    connection, schema, host_a, _, driver, charger, _, start = seed(database)
    vehicle = connection.execute(sql.SQL("""
        insert into {} (user_id, vehicle_model, connector_type)
        values (%s, 'Access EV', 'type2') returning id
    """).format(table(schema, "vehicles")), (driver,)).fetchone()["id"]
    booking = connection.execute(sql.SQL("""
        insert into {} (driver_id, charger_id, vehicle_id, start_time, end_time, status)
        values (%s, %s, %s, %s, %s, %s) returning id
    """).format(table(schema, "bookings")), (
        driver, charger, vehicle, start, start + timedelta(hours=1), "pending"
    )).fetchone()["id"]
    repository = BookingRepository(connection, schema)
    assert repository.get_access(booking, driver) is None
    connection.execute(sql.SQL("update {} set status = 'confirmed' where id = %s").format(
        table(schema, "bookings")
    ), (booking,))
    access = repository.get_access(booking, driver)
    assert access["status"] == "confirmed"
    assert access["private_address"] == "Private"
    assert repository.get_access(booking, host_a) is None
