"""
generator.py
Generates random web-service events.

Why these event types?
A real web service mostly emits three kinds of signals we care about:
  - page_view : how users move through the product (traffic)
  - purchase  : the revenue-generating action (money)
  - error     : reliability problems (health)
Two would satisfy the spec, but these three let the analysis answer the
three questions a service owner actually asks: Are people using it? Are
they paying? Is it breaking?
"""

import random
import uuid
from datetime import datetime, timedelta

EVENT_TYPES = ["page_view", "purchase", "error"]

# Weighted so the data looks realistic: lots of views, fewer purchases,
# rare errors. (Real funnels are top-heavy.)
EVENT_WEIGHTS = [0.70, 0.20, 0.10]

PAGES = ["/", "/products", "/products/42", "/cart", "/checkout", "/search"]
ERROR_CODES = ["500", "502", "TIMEOUT", "DB_CONN", "404"]


def _random_event(now: datetime) -> dict:
    """Build one event dict with only the fields relevant to its type."""
    event_type = random.choices(EVENT_TYPES, weights=EVENT_WEIGHTS, k=1)[0]

    # Spread events over the last 24 hours so the hourly-trend chart is meaningful.
    event_time = now - timedelta(seconds=random.randint(0, 24 * 60 * 60))

    event = {
        "event_type": event_type,
        "user_id": random.randint(1, 50),          # 50 distinct users
        "session_id": str(uuid.uuid4()),
        "page_url": None,
        "amount": None,
        "error_code": None,
        "event_time": event_time,
    }

    if event_type == "page_view":
        event["page_url"] = random.choice(PAGES)
    elif event_type == "purchase":
        event["page_url"] = "/checkout"
        event["amount"] = round(random.uniform(5_000, 200_000), 2)  # KRW
    elif event_type == "error":
        event["page_url"] = random.choice(PAGES)
        event["error_code"] = random.choice(ERROR_CODES)

    return event


def generate_events(count: int = 1000) -> list[dict]:
    """Generate `count` events. Default 1000 keeps the demo fast but non-trivial."""
    now = datetime.now()
    return [_random_event(now) for _ in range(count)]
