"""
analyze.py
The aggregation layer. Each function is one SQL query that answers one
business question, and returns plain Python data the visualization layer
can chart. The SQL is intentionally simple and index-friendly.
"""


def count_by_event_type(conn) -> list[tuple]:
    """Q1. How many of each event type? (traffic mix)"""
    sql = """
        SELECT event_type, COUNT(*) AS cnt
        FROM events
        GROUP BY event_type
        ORDER BY cnt DESC
    """
    with conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def top_users_by_event_count(conn, limit: int = 10) -> list[tuple]:
    """Q2. Which users are most active? (engagement)"""
    sql = """
        SELECT user_id, COUNT(*) AS cnt
        FROM events
        GROUP BY user_id
        ORDER BY cnt DESC
        LIMIT %s
    """
    with conn.cursor() as cur:
        cur.execute(sql, (limit,))
        return cur.fetchall()


def events_by_hour(conn) -> list[tuple]:
    """Q3. How does volume change across the day? (traffic trend)"""
    sql = """
        SELECT HOUR(event_time) AS hr, COUNT(*) AS cnt
        FROM events
        GROUP BY HOUR(event_time)
        ORDER BY hr
    """
    with conn.cursor() as cur:
        cur.execute(sql)
        return cur.fetchall()


def error_ratio(conn) -> float:
    """Q4. What share of all events are errors? (reliability)"""
    sql = """
        SELECT
            SUM(event_type = 'error') AS errors,
            COUNT(*)                  AS total
        FROM events
    """
    with conn.cursor() as cur:
        cur.execute(sql)
        errors, total = cur.fetchone()
    return (errors / total) if total else 0.0


def print_summary(conn) -> dict:
    """Run all analyses, print them to the log, and return the results."""
    by_type = count_by_event_type(conn)
    top_users = top_users_by_event_count(conn)
    by_hour = events_by_hour(conn)
    err_ratio = error_ratio(conn)

    print("\n=== Analysis ===")
    print("Q1. Events by type:")
    for t, c in by_type:
        print(f"    {t:<10} {c}")
    print("Q2. Top users by event count:")
    for u, c in top_users:
        print(f"    user {u:<4} {c}")
    print("Q3. Events by hour:")
    for h, c in by_hour:
        print(f"    {h:02d}:00  {c}")
    print(f"Q4. Error ratio: {err_ratio:.2%}\n")

    return {
        "by_type": by_type,
        "top_users": top_users,
        "by_hour": by_hour,
        "error_ratio": err_ratio,
    }
