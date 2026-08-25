"""Manual-import fallback for when the live LeetCode fetch fails or is
rate-limited. Accepts a simple CSV (or already-parsed rows) and produces the
same NormalizedProfile the live path produces, so the rest of the app is
agnostic to how the data arrived.

Expected CSV columns:
  easy_solved, medium_solved, hard_solved, total_submissions,
  accepted_submissions, contest_rating, contest_attended, active_days_90d,
  topic_name, topic_solved_count

One row per topic; the difficulty/submission/contest columns only need to be
populated on the first row (repeated values on later rows are ignored).
"""

import csv
import io

from app.scoring.topics import CORE_TOPICS

from .schema import NormalizedProfile, NormalizedTopicStat


class ManualImportError(Exception):
    pass


def _to_int(value: str | None, default: int = 0) -> int:
    if value in (None, ""):
        return default
    return int(float(value))


def _to_float(value: str | None) -> float | None:
    if value in (None, ""):
        return None
    return float(value)


def parse_manual_csv(csv_text: str, username: str) -> NormalizedProfile:
    reader = csv.DictReader(io.StringIO(csv_text))
    rows = list(reader)
    if not rows:
        raise ManualImportError("CSV has no data rows")

    first = rows[0]
    required = {"easy_solved", "medium_solved", "hard_solved"}
    missing = required - set(first.keys())
    if missing:
        raise ManualImportError(f"CSV missing required columns: {sorted(missing)}")

    topic_stats = []
    for row in rows:
        topic_name = (row.get("topic_name") or "").strip()
        if not topic_name:
            continue
        if topic_name not in CORE_TOPICS:
            raise ManualImportError(
                f"Unknown topic '{topic_name}', expected one of {CORE_TOPICS}"
            )
        topic_stats.append(
            NormalizedTopicStat(
                topic_name=topic_name,
                solved_count=_to_int(row.get("topic_solved_count")),
            )
        )

    total_submissions = _to_int(first.get("total_submissions"))
    accepted_submissions = _to_int(first.get("accepted_submissions"))
    acceptance_rate = accepted_submissions / total_submissions if total_submissions > 0 else None

    return NormalizedProfile(
        username=username,
        easy_solved=_to_int(first.get("easy_solved")),
        medium_solved=_to_int(first.get("medium_solved")),
        hard_solved=_to_int(first.get("hard_solved")),
        acceptance_rate=acceptance_rate,
        contest_rating=_to_float(first.get("contest_rating")),
        contest_global_ranking=None,
        contest_attended=_to_int(first.get("contest_attended")),
        active_days_90d=_to_int(first.get("active_days_90d")),
        topic_stats=topic_stats,
        source="manual",
    )
