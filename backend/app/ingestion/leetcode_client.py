"""Thin client for LeetCode's public (unofficial) GraphQL endpoint.

This is a third-party internal API with no stability guarantee. Field
availability was hand-verified against the live endpoint on 2026-08-25;
if LeetCode changes the schema, only this file and normalizer.py need
updating — nothing downstream depends on the raw shape.
"""

import httpx

from app.config import settings

PROFILE_QUERY = """
query getUserProfile($username: String!) {
  matchedUser(username: $username) {
    username
    submitStats {
      acSubmissionNum { difficulty count submissions }
      totalSubmissionNum { difficulty count submissions }
    }
    tagProblemCounts {
      advanced { tagName tagSlug problemsSolved }
      intermediate { tagName tagSlug problemsSolved }
      fundamental { tagName tagSlug problemsSolved }
    }
    userCalendar { submissionCalendar }
  }
  userContestRanking(username: $username) {
    rating
    globalRanking
    attendedContestsCount
    topPercentage
  }
}
"""


class LeetCodeUserNotFound(Exception):
    pass


class LeetCodeFetchError(Exception):
    pass


def fetch_raw_profile(username: str, timeout: float = 10.0) -> dict:
    """Fetch the raw GraphQL response for a public username. Raises
    LeetCodeUserNotFound if the username doesn't resolve, LeetCodeFetchError
    on any other network/HTTP failure. Never retries aggressively — callers
    own backoff/rate-limit policy.
    """
    try:
        resp = httpx.post(
            settings.leetcode_graphql_url,
            json={"query": PROFILE_QUERY, "variables": {"username": username}},
            headers={
                "Content-Type": "application/json",
                "Referer": "https://leetcode.com",
            },
            timeout=timeout,
        )
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        raise LeetCodeFetchError(str(exc)) from exc

    payload = resp.json()
    if payload.get("errors"):
        raise LeetCodeFetchError(str(payload["errors"]))

    data = payload.get("data") or {}
    if not data.get("matchedUser"):
        raise LeetCodeUserNotFound(username)

    return data
