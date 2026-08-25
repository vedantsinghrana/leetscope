"""Maps LeetCode's raw GraphQL response into the internal NormalizedProfile
schema. This is the ONLY place that should know the shape of the raw
response — routers, scoring, and storage all operate on NormalizedProfile.
"""

import json
import time

from app.scoring.topics import TAG_SLUG_TO_CORE_TOPIC

from .schema import NormalizedProfile, NormalizedTopicStat

SECONDS_PER_DAY = 86400
ACTIVE_WINDOW_DAYS = 90


def _count_by_difficulty(sub_stat_list: list[dict]) -> dict[str, int]:
    return {row["difficulty"]: row["count"] for row in sub_stat_list}


def _aggregate_topics(tag_problem_counts: dict) -> list[NormalizedTopicStat]:
    core_counts: dict[str, int] = {}
    for bucket in ("fundamental", "intermediate", "advanced"):
        for entry in tag_problem_counts.get(bucket) or []:
            core_topic = TAG_SLUG_TO_CORE_TOPIC.get(entry["tagSlug"])
            if core_topic is None:
                continue
            solved = entry["problemsSolved"]
            # A problem can carry multiple sub-tags that roll up to the same
            # core topic (e.g. "tree" and "binary-tree"); take the max of
            # overlapping sub-tags rather than summing, to avoid double-count.
            core_counts[core_topic] = max(core_counts.get(core_topic, 0), solved)
    return [
        NormalizedTopicStat(topic_name=topic, solved_count=count)
        for topic, count in core_counts.items()
    ]


def _active_days_in_window(submission_calendar_json: str, window_days: int = ACTIVE_WINDOW_DAYS) -> int:
    try:
        calendar = json.loads(submission_calendar_json or "{}")
    except (json.JSONDecodeError, TypeError):
        return 0

    cutoff = time.time() - window_days * SECONDS_PER_DAY
    active_days = 0
    for day_ts_str, count in calendar.items():
        try:
            day_ts = int(day_ts_str)
        except ValueError:
            continue
        if day_ts >= cutoff and count and int(count) > 0:
            active_days += 1
    return active_days


def normalize_raw_profile(raw: dict, username: str) -> NormalizedProfile:
    matched_user = raw["matchedUser"]
    submit_stats = matched_user["submitStats"]

    ac_by_diff = _count_by_difficulty(submit_stats["acSubmissionNum"])
    total_by_diff = _count_by_difficulty(submit_stats["totalSubmissionNum"])

    contest = raw.get("userContestRanking") or {}

    total_submissions = total_by_diff.get("All", 0)
    accepted_submissions = ac_by_diff.get("All", 0)
    acceptance_rate = accepted_submissions / total_submissions if total_submissions > 0 else None

    return NormalizedProfile(
        username=username,
        easy_solved=ac_by_diff.get("Easy", 0),
        medium_solved=ac_by_diff.get("Medium", 0),
        hard_solved=ac_by_diff.get("Hard", 0),
        acceptance_rate=acceptance_rate,
        contest_rating=contest.get("rating"),
        contest_global_ranking=contest.get("globalRanking"),
        contest_attended=contest.get("attendedContestsCount") or 0,
        active_days_90d=_active_days_in_window(
            matched_user.get("userCalendar", {}).get("submissionCalendar", "{}")
        ),
        topic_stats=_aggregate_topics(matched_user.get("tagProblemCounts") or {}),
        source="live",
    )
