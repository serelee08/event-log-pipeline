"""
main.py
The pipeline entry point. Runs the five steps end to end:
  generate -> store -> analyze -> visualize.
This is what the container executes on `docker compose up`.
"""

import os

from generator import generate_events
from db import get_connection, init_schema, insert_events
from analyze import print_summary
from visualize import render_all


def main() -> None:
    event_count = int(os.getenv("EVENT_COUNT", "1000"))

    print("[pipeline] starting")
    conn = get_connection()
    try:
        init_schema(conn)

        events = generate_events(event_count)
        print(f"[pipeline] generated {len(events)} events")
        insert_events(conn, events)

        results = print_summary(conn)
        render_all(results)
    finally:
        conn.close()
    print("[pipeline] done")


if __name__ == "__main__":
    main()
