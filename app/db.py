"""
db.py
Owns everything that touches MySQL: connecting (with retry), creating the
schema, and inserting events in batches.

Production concern handled here: when the whole stack starts with
`docker compose up`, the app container is usually ready BEFORE MySQL has
finished initializing. So we never assume the DB is up — we retry with a
backoff until it answers, then proceed.
"""

import os
import time
import pathlib

import mysql.connector
from mysql.connector import Error

# 12-factor: read config from environment, never hardcode.
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "db"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "appuser"),
    "password": os.getenv("DB_PASSWORD", "apppass"),
    "database": os.getenv("DB_NAME", "events_db"),
}

SCHEMA_PATH = pathlib.Path(__file__).parent.parent / "sql" / "schema.sql"


def get_connection(max_retries: int = 30, delay: float = 2.0):
    """Connect to MySQL, retrying until it's ready (or we give up)."""
    last_error = None
    for attempt in range(1, max_retries + 1):
        try:
            conn = mysql.connector.connect(**DB_CONFIG)
            print(f"[db] connected to MySQL on attempt {attempt}")
            return conn
        except Error as exc:
            last_error = exc
            print(f"[db] MySQL not ready (attempt {attempt}/{max_retries}): {exc}")
            time.sleep(delay)
    raise RuntimeError(f"Could not connect to MySQL after {max_retries} tries: {last_error}")


def init_schema(conn) -> None:
    """Create the events table if it doesn't exist."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        for statement in schema_sql.split(";"):
            if statement.strip():
                cur.execute(statement)
    conn.commit()
    print("[db] schema ready")


def insert_events(conn, events: list[dict], batch_size: int = 500) -> int:
    """
    Insert events using a parameterized, batched executemany().
    - Parameterized (%s) instead of string formatting -> no SQL injection,
      and the driver reuses the prepared statement.
    - Batched -> far fewer round-trips than one INSERT per row.
    """
    sql = """
        INSERT INTO events
            (event_type, user_id, session_id, page_url, amount, error_code, event_time)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    rows = [
        (
            e["event_type"], e["user_id"], e["session_id"],
            e["page_url"], e["amount"], e["error_code"], e["event_time"],
        )
        for e in events
    ]

    inserted = 0
    with conn.cursor() as cur:
        for i in range(0, len(rows), batch_size):
            chunk = rows[i:i + batch_size]
            cur.executemany(sql, chunk)
            inserted += cur.rowcount
        conn.commit()
    print(f"[db] inserted {inserted} events")
    return inserted
