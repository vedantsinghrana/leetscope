"""Turns a snapshot + score breakdown into 2-3 ready-to-use resume bullets.

Deliberately template-based rather than LLM-driven: the spec's optional LLM
feedback layer is for natural-language *feedback*, gated behind
LLM_FEEDBACK_ENABLED, and this should-have needs to work with no API key
configured at all.
"""

from app.scoring.topics import CORE_TOPICS, STRONG_THRESHOLD

MAX_BULLETS = 3
TOP_STRONG_TOPICS = 3
READINESS_BULLET_THRESHOLD = 70.0


def _format_topic(name: str) -> str:
    return name.replace("_", " ")


def _volume_bullet(easy: int, medium: int, hard: int, acceptance_rate: float | None) -> str | None:
    total = easy + medium + hard
    if total == 0:
        return None
    bullet = f"Solved {total} algorithmic problems on LeetCode ({easy} Easy, {medium} Medium, {hard} Hard)"
    if acceptance_rate is not None:
        bullet += f", maintaining a {round(acceptance_rate * 100)}% submission acceptance rate"
    return bullet + "."


def _contest_bullet(contest_rating: float | None, contest_percentile: float | None) -> str | None:
    if contest_rating is None:
        return None
    bullet = f"Achieved a LeetCode contest rating of {round(contest_rating)}"
    if contest_percentile is not None:
        bullet += f", ranking in the top {round(contest_percentile)}% of competitors globally"
    return bullet + "."


def _topic_strength_bullet(topic_mastery: dict[str, float]) -> str | None:
    strong_topics = sorted(
        (t for t in CORE_TOPICS if topic_mastery.get(t, 0.0) >= STRONG_THRESHOLD),
        key=lambda t: topic_mastery.get(t, 0.0),
        reverse=True,
    )[:TOP_STRONG_TOPICS]
    if not strong_topics:
        return None
    formatted = [_format_topic(t) for t in strong_topics]
    if len(formatted) == 1:
        topics_str = formatted[0]
    else:
        topics_str = ", ".join(formatted[:-1]) + f", and {formatted[-1]}"
    return f"Demonstrated strong proficiency in {topics_str} through targeted algorithmic practice."


def _readiness_bullet(composite_score: float, topic_mastery: dict[str, float]) -> str | None:
    if composite_score < READINESS_BULLET_THRESHOLD:
        return None
    covered = sum(1 for t in CORE_TOPICS if topic_mastery.get(t, 0.0) > 0)
    return (
        f"Attained an interview-readiness score of {round(composite_score)}/100 through "
        f"structured practice spanning {covered} of {len(CORE_TOPICS)} core data structures & "
        "algorithms topics."
    )


def generate_resume_bullets(
    easy_solved: int,
    medium_solved: int,
    hard_solved: int,
    acceptance_rate: float | None,
    contest_rating: float | None,
    composite_score: float,
    topic_mastery: dict[str, float],
    contest_percentile: float | None = None,
) -> list[str]:
    candidates = [
        _volume_bullet(easy_solved, medium_solved, hard_solved, acceptance_rate),
        _contest_bullet(contest_rating, contest_percentile),
        _topic_strength_bullet(topic_mastery),
        _readiness_bullet(composite_score, topic_mastery),
    ]
    return [bullet for bullet in candidates if bullet is not None][:MAX_BULLETS]
