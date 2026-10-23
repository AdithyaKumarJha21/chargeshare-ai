from functools import lru_cache
from typing import Generator

from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import get_settings


@lru_cache
def get_connection_pool() -> ConnectionPool:
    """Create the shared PostgreSQL pool lazily from DATABASE_URL."""
    return ConnectionPool(
        conninfo=get_settings().database_url,
        kwargs={"row_factory": dict_row, "prepare_threshold": None},
        open=False,
    )


def get_db_connection() -> Generator[Connection, None, None]:
    pool = get_connection_pool()
    if pool.closed:
        pool.open()
    with pool.connection() as connection:
        yield connection
