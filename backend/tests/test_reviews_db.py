"""Database proof for review and report ownership rules."""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.errors import CheckViolation, UniqueViolation
from psycopg.rows import dict_row

from app.repositories.reports import ReportRepository
from app.repositories.reviews import ReviewConflictError, ReviewRepository

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL is not set; review database tests require a scratch database.",
)


def q(schema: str, table: str) -> sql.Identifier:
    return sql.Identifier(schema, table)


def apply_migrations(connection, schema: str, auth_schema: str) -> None:
    root = Path(__file__).resolve().parents[2]
    connection.execute(sql.SQL("create schema {}").format(sql.Identifier(auth_schema)))
    connection.execute(sql.SQL("""
        create function {}.uid() returns uuid language sql stable as $function$
        select current_setting('request.jwt.claim.sub', true)::uuid $function$
    """).format(sql.Identifier(auth_schema)))
    connection.execute(
        sql.SQL("create table {} (id uuid primary key, raw_user_meta_data jsonb not null default ").format(
            q(auth_schema, "users")
        ) + sql.Literal("{}") + sql.SQL("::jsonb, email text, phone text)")
    )
    connection.execute(sql.SQL("create schema {}").format(sql.Identifier(schema)))
    connection.execute(sql.SQL("set search_path to {}, {}").format(
        sql.Identifier(schema), sql.Identifier(auth_schema)
    ))
    for name in ("0001_initial_schema.sql", "0002_profile_trigger.sql",
                 "0003_booking_cancellation.sql", "0004_session_policies.sql",
                 "0005_report_subject_constraint.sql"):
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
            apply_migrations(connection, schema, auth_schema)
            yield connection, schema, auth_schema
        finally:
            connection.execute(sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(schema)))
            connection.execute(sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(auth_schema)))


def seed(database):
    connection, schema, auth_schema = database
    users = [str(uuid4()) for _ in range(4)]
    for user_id in users:
        connection.execute(sql.SQL("insert into {} (id) values (%s)").format(q(auth_schema, "users")), (user_id,))
    host, driver, other_driver, _ = users
    for user_id, is_host in ((host, True), (driver, False), (other_driver, False)):
        connection.execute(sql.SQL(
            "update {} set name = %s, is_host = %s, is_driver = true where id = %s"
        ).format(q(schema, "profiles")), (user_id[:8], is_host, user_id))
    charger = str(uuid4())
    vehicle = str(uuid4())
    booking = str(uuid4())
    start = datetime.now(timezone.utc) - timedelta(hours=3)
    end = start + timedelta(hours=1)
    connection.execute(sql.SQL(
        "insert into {} (id, user_id, vehicle_model, connector_type) values (%s, %s, 'EV', 'type2')"
    ).format(q(schema, "vehicles")), (vehicle, driver))
    connection.execute(sql.SQL("""
        insert into {} (id, host_id, title, public_latitude, public_longitude, private_address,
          exact_latitude, exact_longitude, connector_type, power_kw, price_per_hour)
        values (%s, %s, 'Charger', 12.97, 77.59, 'Private', 12.97, 77.59, 'type2', 7.2, 200)
    """).format(q(schema, "chargers")), (charger, host))
    connection.execute(sql.SQL("""
        insert into {} (id, driver_id, charger_id, vehicle_id, start_time, end_time, status, estimated_cost)
        values (%s, %s, %s, %s, %s, %s, 'pending', 275)
    """).format(q(schema, "bookings")), (booking, driver, charger, vehicle, start, end))
    return connection, schema, host, driver, other_driver, UUID(charger), UUID(booking)


def test_pending_review_rejected_and_completed_review_accepted(database):
    connection, schema, host, driver, _, _, booking = seed(database)
    repository = ReviewRepository(connection, schema)
    assert repository.create_review(driver, booking, 5, "Good") is None
    connection.execute(sql.SQL("update {} set status = 'completed' where id = %s").format(q(schema, "bookings")), (booking,))
    assert repository.create_review(driver, booking, 5, "Good")["rating"] == 5


def test_second_review_is_rejected(database):
    connection, schema, _, driver, _, _, booking = seed(database)
    connection.execute(sql.SQL("update {} set status = 'completed' where id = %s").format(q(schema, "bookings")), (booking,))
    repository = ReviewRepository(connection, schema)
    repository.create_review(driver, booking, 5, "Good")
    with pytest.raises(ReviewConflictError):
        repository.create_review(driver, booking, 4, "Again")


def test_different_driver_cannot_review(database):
    connection, schema, _, _, other_driver, _, booking = seed(database)
    connection.execute(sql.SQL("update {} set status = 'completed' where id = %s").format(q(schema, "bookings")), (booking,))
    assert ReviewRepository(connection, schema).create_review(other_driver, booking, 5, "No") is None


def test_report_ownership_rules(database):
    connection, schema, host, driver, other_driver, charger, booking = seed(database)
    reports = ReportRepository(connection, schema)
    assert reports.create_report(other_driver, booking, None, "No") is None
    booking_report = reports.create_report(driver, booking, None, "Booking issue")
    assert booking_report is not None
    assert booking_report["booking_id"] == booking
    assert booking_report["charger_id"] is None
    assert reports.create_report(host, None, charger, "Host") is not None
    assert reports.create_report(other_driver, None, charger, "No") is None


def test_report_subject_constraint_rejects_invalid_cardinality(database):
    connection, schema, _, driver, _, charger, booking = seed(database)
    reports_table = q(schema, "reports")

    with pytest.raises(CheckViolation):
        connection.execute(
            sql.SQL(
                "insert into {} (reporter_id, reason) values (%s, 'No subject')"
            ).format(reports_table),
            (driver,),
        )

    with pytest.raises(CheckViolation):
        connection.execute(
            sql.SQL(
                "insert into {} (reporter_id, charger_id, booking_id, reason) "
                "values (%s, %s, %s, 'Two subjects')"
            ).format(reports_table),
            (driver, charger, booking),
        )
