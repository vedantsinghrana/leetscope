"""Redis-backed cache for raw profile fetches, so a dashboard reload doesn't
re-hit LeetCode every time. Fails open: if Redis is unreachable, callers just
get a cache miss instead of a crash.
"""

import json
import logging

import redis

from app.config import settings

logger = logging.getLogger("leetscope.ingestion")

_client: redis.Redis | None = None


def _get_client() -> redis.Redis | None:
    global _client
    if _client is None:
        try:
            _client = redis.from_url(settings.redis_url, socket_connect_timeout=1)
            _client.ping()
        except redis.RedisError:
            logger.warning("Redis unavailable, profile caching disabled")
            _client = None
    return _client


def _key(username: str) -> str:
    return f"leetscope:profile:{username.lower()}"


def get_cached_profile(username: str) -> dict | None:
    client = _get_client()
    if client is None:
        return None
    try:
        raw = client.get(_key(username))
    except redis.RedisError:
        return None
    return json.loads(raw) if raw else None


def set_cached_profile(username: str, raw: dict) -> None:
    client = _get_client()
    if client is None:
        return
    try:
        client.setex(_key(username), settings.profile_cache_ttl_seconds, json.dumps(raw))
    except redis.RedisError:
        logger.warning("Failed to write profile cache for %s", username)
