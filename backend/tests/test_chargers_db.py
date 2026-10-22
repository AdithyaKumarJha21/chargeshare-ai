"""Database proof that host roles and charger ownership are SQL-enforced."""

import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.rows import dict_row

from app.repositories.chargers import ChargerRepository
from app.repositories.discovery import DiscoveryRepository
from app.routes.chargers import _round_public_coordinate

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL is not set; database ownership tests require a scratch database.",
)


def _qualified(schema_name: str, table_name: str) -> sql.Identifier:
    return sql.Identifier(schema_name, table_name)


def _apply_isolated_migrations(connection, app_schema: str, auth_schema: str) -> None:
    """Apply schema migrations after safely rewriting their fixed Supabase schemas."""
    repository_root = Path(__file__).resolve().parents[2]
    connection.execute(
        sql.SQL("create schema if not exists {}").format(sql.Identifier(auth_schema))
    )
    connection.execute(
        sql.SQL("""
            create function {}.uid()
            returns uuid
            language sql
            stable
            as $function$
              select current_setting('request.jwt.claim.sub', true)::uuid
            $function$
            """).format(sql.Identifier(auth_schema))
    )
    auth_users_ddl = (
        sql.SQL("""
            create table {} (
              id uuid primary key,
              raw_user_meta_data jsonb not null default
            """).format(_qualified(auth_schema, "users"))
        + sql.Literal("{}")
        + sql.SQL("""::jsonb,
              email text,
              phone text
            )
            """)
    )
    connection.execute(auth_users_ddl)
    connection.execute(sql.SQL("create schema {}").format(sql.Identifier(app_schema)))
    connection.execute(
        sql.SQL("set search_path to {}, {}").format(
            sql.Identifier(app_schema), sql.Identifier(auth_schema)
        )
    )

    for migration_name in ("0001_initial_schema.sql", "0002_profile_trigger.sql"):
        migration = (
            repository_root / "supabase" / "migrations" / migration_name
        ).read_text(encoding="utf-8")
        migration = migration.replace("public.", f"{app_schema}.")
        migration = migration.replace("auth.", f"{auth_schema}.")
        # Generic scratch PostgreSQL instances do not necessarily have Supabase's
        # anon/authenticated roles. Policies remain present but target PUBLIC here.
        migration = migration.replace("to anon, authenticated", "to public")
        migration = migration.replace("to authenticated", "to public")
        connection.execute(migration)


@pytest.fixture
def database_repository():
    app_schema = f"test_{uuid4().hex}"
    auth_schema = f"test_auth_{uuid4().hex}"
    with psycopg.connect(TEST_DATABASE_URL, autocommit=True, row_factory=dict_row) as connection:
        try:
            _apply_isolated_migrations(connection, app_schema, auth_schema)
            yield connection, ChargerRepository(connection, schema=app_schema), app_schema, auth_schema
        finally:
            connection.execute(
                sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(app_schema))
            )
            connection.execute(
                sql.SQL("drop schema if exists {} cascade").format(sql.Identifier(auth_schema))
            )


def _seed_profiles(connection, app_schema: str, auth_schema: str) -> tuple[str, str, str]:
    host_a, host_b, driver = (str(uuid4()), str(uuid4()), str(uuid4()))
    for user_id in (host_a, host_b, driver):
        connection.execute(
            sql.SQL("insert into {} (id) values (%s)").format(
                _qualified(auth_schema, "users")
            ),
            (user_id,),
        )
    # The auth trigger created default driver profiles. Set the roles needed for
    # the ownership proof without bypassing or recreating those profile rows.
    profiles = _qualified(app_schema, "profiles")
    for user_id, name, is_host in (
        (host_a, "Host A", True),
        (host_b, "Host B", True),
        (driver, "Driver", False),
    ):
        connection.execute(
            sql.SQL("""
                update {}
                set name = %s, is_host = %s, is_driver = true
                where id = %s
                """).format(profiles),
            (name, is_host, user_id),
        )
    return host_a, host_b, driver


def _charger_values(latitude: float = 12.971678, longitude: float = 77.594566) -> dict:
    return {
        "title": "Database test charger",
        "description": "Simulated listing",
        "private_address": "42 Example Road, Bengaluru",
        "connector_type": "type2",
        "power_kw": 7.2,
        "price_per_hour": 100,
        "access_instructions": "Call on arrival",
        "exact_latitude": latitude,
        "exact_longitude": longitude,
        "public_latitude": _round_public_coordinate(latitude),
        "public_longitude": _round_public_coordinate(longitude),
    }


def test_repository_enforces_host_role_and_ownership_in_sql(database_repository):
    connection, repository, app_schema, auth_schema = database_repository
    host_a, host_b, driver = _seed_profiles(connection, app_schema, auth_schema)

    assert repository.create(driver, _charger_values()) is None
    charger_count = connection.execute(
        sql.SQL("select count(*) as count from {}").format(
            _qualified(app_schema, "chargers")
        )
    ).fetchone()
    assert charger_count["count"] == 0

    charger = repository.create(host_a, _charger_values())
    assert charger is not None
    charger_id = charger["id"]
    assert str(charger["host_id"]) == host_a

    assert repository.get_owned(charger_id, host_b) is None
    assert repository.update_owned(charger_id, host_b, {"title": "Changed by Host B"}) is None
    assert repository.deactivate_owned(charger_id, host_b) is None
    unchanged = repository.get_owned(charger_id, host_a)
    assert unchanged["title"] == "Database test charger"
    assert unchanged["status"] == "active"

    assert repository.get_owned(charger_id, host_a) is not None
    new_latitude, new_longitude = 12.987654, 77.512345
    updated = repository.update_owned(
        charger_id,
        host_a,
        {
            "exact_latitude": new_latitude,
            "exact_longitude": new_longitude,
            "public_latitude": _round_public_coordinate(new_latitude),
            "public_longitude": _round_public_coordinate(new_longitude),
        },
    )
    assert updated is not None
    assert float(updated["public_latitude"]) == _round_public_coordinate(new_latitude)
    assert float(updated["public_longitude"]) == _round_public_coordinate(new_longitude)

    deactivated = repository.deactivate_owned(charger_id, host_a)
    assert deactivated is not None
    assert deactivated["status"] == "inactive"


def test_inactive_charger_is_not_publicly_readable(database_repository):
    connection, repository, app_schema, auth_schema = database_repository
    host_a, _, _ = _seed_profiles(connection, app_schema, auth_schema)
    charger = repository.create(host_a, _charger_values())
    charger_id = charger["id"]
    repository.deactivate_owned(charger_id, host_a)
    assert DiscoveryRepository(connection, schema=app_schema).get_public(charger_id) is None
