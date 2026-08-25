"""Gap analysis: ranks which of a user's weak/developing topics matter most
for a given target company, using the curated company_topic_weights dataset.

Pure function — no DB access — so it's directly unit-testable.
"""

from dataclasses import dataclass

from app.scoring.topics import CORE_TOPICS, mastery_bucket


@dataclass
class GapItem:
    topic: str
    mastery: float
    bucket: str
    company_weight: float  # normalized 0..1 relative to this company's max
    gap_score: float  # company_weight * (1 - mastery); higher = more urgent


def analyze_gap(
    topic_mastery: dict[str, float],
    company_topic_weights: dict[str, float],
    include_buckets: tuple[str, ...] = ("weak", "developing"),
) -> list[GapItem]:
    if not company_topic_weights:
        return []

    max_weight = max(company_topic_weights.values())
    if max_weight <= 0:
        return []

    items = []
    for topic in CORE_TOPICS:
        raw_weight = company_topic_weights.get(topic, 0.0)
        if raw_weight <= 0:
            continue

        mastery = topic_mastery.get(topic, 0.0)
        bucket = mastery_bucket(mastery)
        if bucket not in include_buckets:
            continue

        normalized_weight = raw_weight / max_weight
        gap_score = normalized_weight * (1 - mastery)
        items.append(
            GapItem(
                topic=topic,
                mastery=mastery,
                bucket=bucket,
                company_weight=normalized_weight,
                gap_score=gap_score,
            )
        )

    items.sort(key=lambda item: item.gap_score, reverse=True)
    return items
