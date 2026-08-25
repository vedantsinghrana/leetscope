"""Public interface to ingestion. Route handlers call ONLY this module —
never leetcode_client or normalizer directly — so a change to the upstream
GraphQL schema or the caching strategy stays contained here.
"""

import logging

from .cache import get_cached_profile, set_cached_profile
from .leetcode_client import LeetCodeFetchError, LeetCodeUserNotFound, fetch_raw_profile
from .normalizer import normalize_raw_profile
from .schema import NormalizedProfile

logger = logging.getLogger("leetscope.ingestion")

__all__ = ["fetch_profile", "IngestionUnavailable", "LeetCodeUserNotFound"]


class IngestionUnavailable(Exception):
    """Live fetch failed and no cached raw response was available. Callers
    should fall back to the last stored DB snapshot or prompt manual import.
    """


def fetch_profile(username: str, use_cache: bool = True) -> NormalizedProfile:
    if use_cache:
        cached_raw = get_cached_profile(username)
        if cached_raw is not None:
            return normalize_raw_profile(cached_raw, username)

    try:
        raw = fetch_raw_profile(username)
    except LeetCodeUserNotFound:
        raise
    except LeetCodeFetchError as exc:
        logger.error("ingestion_failure username=%s error=%s", username, exc)
        raise IngestionUnavailable(str(exc)) from exc

    set_cached_profile(username, raw)
    return normalize_raw_profile(raw, username)
