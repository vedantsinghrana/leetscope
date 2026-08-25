"""Per-user cooldown on our own /fetch endpoint, so a page-refresh spam
doesn't turn into hammering LeetCode's endpoint. Backed by Redis (atomic
SETNX+TTL); fails open if Redis is unavailable rather than blocking usage.
"""

from app.config import settings
from app.ingestion.cache import _get_client


def check_and_set_cooldown(user_id: int) -> bool:
    """Returns True if this call is allowed (and starts a new cooldown),
    False if the caller is still within a prior cooldown window."""
    client = _get_client()
    if client is None:
        return True

    key = f"leetscope:fetch_cooldown:{user_id}"
    was_set = client.set(key, "1", nx=True, ex=settings.fetch_cooldown_seconds)
    return bool(was_set)
