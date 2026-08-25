"""Composite readiness score, per the LeetScope spec §4.

Pure functions only — no DB/network access — so this module is trivially
unit-testable against known input snapshots.
"""

from dataclasses import dataclass

from app.ingestion.schema import NormalizedProfile

from .topics import CORE_TOPICS, BREADTH_THRESHOLD, DEFAULT_TOPIC_TARGET

BASE_WEIGHTS = {
    "volume": 0.25,
    "breadth": 0.20,
    "contest": 0.20,
    "consistency": 0.15,
    "quality": 0.10,
    "alignment": 0.10,
}

# Approximate weighted total (easy*1 + medium*3 + hard*5) for a NeetCode
# 150-style curated list (~30 easy / ~90 medium / ~30 hard). Configurable
# because "full readiness" is a product decision, not a derived constant.
BENCHMARK_WEIGHTED_TOTAL = 450
CONTEST_RATING_FLOOR = 1200
CONTEST_RATING_SPAN = 1500
CONSISTENCY_WINDOW_DAYS = 90
COMPANY_ALIGNMENT_TOP_N = 10


def clip(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def volume_subscore(easy: int, medium: int, hard: int, benchmark: float = BENCHMARK_WEIGHTED_TOTAL) -> float:
    weighted = easy * 1 + medium * 3 + hard * 5
    return clip(weighted / benchmark)


def breadth_subscore(topic_solved_counts: dict[str, int], threshold: int = BREADTH_THRESHOLD) -> float:
    covered = sum(1 for topic in CORE_TOPICS if topic_solved_counts.get(topic, 0) >= threshold)
    return covered / len(CORE_TOPICS)


def contest_subscore(rating: float | None, percentile: float | None = None) -> float | None:
    if rating is None:
        return None
    rating_component = clip((rating - CONTEST_RATING_FLOOR) / CONTEST_RATING_SPAN)
    if percentile is None:
        return rating_component
    percentile_component = clip(1 - percentile / 100)
    return (rating_component + percentile_component) / 2


def consistency_subscore(active_days_in_window: int, window_days: int = CONSISTENCY_WINDOW_DAYS) -> float:
    return clip(active_days_in_window / window_days)


def quality_subscore(acceptance_rate: float | None) -> float | None:
    if acceptance_rate is None:
        return None
    return clip(acceptance_rate)


def alignment_subscore(
    topic_solved_counts: dict[str, int],
    company_topic_weights: dict[str, float] | None,
    top_n: int = COMPANY_ALIGNMENT_TOP_N,
    per_topic_target: int = DEFAULT_TOPIC_TARGET,
) -> float | None:
    if not company_topic_weights:
        return None
    top_topics = sorted(company_topic_weights.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
    total_weight = sum(weight for _, weight in top_topics)
    if total_weight <= 0:
        return None
    covered = sum(
        weight * min(topic_solved_counts.get(topic, 0) / per_topic_target, 1.0)
        for topic, weight in top_topics
    )
    return covered / total_weight


def redistribute_weights(base_weights: dict[str, float], raw_scores: dict[str, float | None]) -> dict[str, float]:
    """When a sub-score is unavailable (e.g. no contest history, no target
    company set), its weight is redistributed proportionally across the
    remaining active sub-scores rather than silently scoring it as zero.
    """
    active_total = sum(w for k, w in base_weights.items() if raw_scores.get(k) is not None)
    inactive_total = sum(w for k, w in base_weights.items() if raw_scores.get(k) is None)

    if active_total <= 0:
        return dict(base_weights)

    return {
        k: (w + inactive_total * (w / active_total)) if raw_scores.get(k) is not None else 0.0
        for k, w in base_weights.items()
    }


@dataclass
class ScoreBreakdown:
    composite: float
    volume: float
    breadth: float
    contest: float | None
    consistency: float
    quality: float | None
    alignment: float | None
    weights_used: dict[str, float]


def compute_score(
    profile: NormalizedProfile,
    target_company_topic_weights: dict[str, float] | None = None,
    contest_percentile: float | None = None,
) -> ScoreBreakdown:
    topic_solved_counts = {stat.topic_name: stat.solved_count for stat in profile.topic_stats}

    raw_scores: dict[str, float | None] = {
        "volume": volume_subscore(profile.easy_solved, profile.medium_solved, profile.hard_solved),
        "breadth": breadth_subscore(topic_solved_counts),
        "contest": contest_subscore(profile.contest_rating, contest_percentile),
        "consistency": consistency_subscore(profile.active_days_90d),
        "quality": quality_subscore(profile.acceptance_rate),
        "alignment": alignment_subscore(topic_solved_counts, target_company_topic_weights),
    }

    weights = redistribute_weights(BASE_WEIGHTS, raw_scores)
    composite = sum((raw_scores[k] or 0.0) * weights[k] for k in raw_scores) * 100

    return ScoreBreakdown(
        composite=round(composite, 2),
        volume=raw_scores["volume"],
        breadth=raw_scores["breadth"],
        contest=raw_scores["contest"],
        consistency=raw_scores["consistency"],
        quality=raw_scores["quality"],
        alignment=raw_scores["alignment"],
        weights_used=weights,
    )


def topic_mastery_map(profile: NormalizedProfile, target: int = DEFAULT_TOPIC_TARGET) -> dict[str, float]:
    topic_solved_counts = {stat.topic_name: stat.solved_count for stat in profile.topic_stats}
    return {
        topic: min(topic_solved_counts.get(topic, 0) / target, 1.0)
        for topic in CORE_TOPICS
    }
