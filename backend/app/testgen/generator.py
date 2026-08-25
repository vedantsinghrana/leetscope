"""Static test generation: pulls a problem set weighted toward the user's
weakest topics and (if set) the target company's highest-frequency topics,
with difficulty ramping easy -> medium -> hard across the test. Per §11 step
6, this is the version to get right before layering adaptive difficulty
(adaptive.py) on top.
"""

import random
from dataclasses import dataclass

from app.scoring.topics import CORE_TOPICS

DIFFICULTY_RAMP_BREAKPOINTS = (0.34, 0.7)  # fraction-of-test cutoffs: easy | medium | hard


@dataclass
class GeneratedQuestion:
    topic_name: str
    difficulty: str
    problem_ref: str
    order_index: int


def select_topics(
    topic_mastery: dict[str, float],
    company_topic_weights: dict[str, float] | None,
    weak_count: int = 3,
    company_top_n: int = 3,
) -> list[str]:
    weakest = sorted(CORE_TOPICS, key=lambda t: topic_mastery.get(t, 0.0))[:weak_count]
    topics = list(weakest)

    if company_topic_weights:
        top_company_topics = sorted(
            company_topic_weights.items(), key=lambda kv: kv[1], reverse=True
        )[:company_top_n]
        for topic, _ in top_company_topics:
            if topic not in topics:
                topics.append(topic)

    return topics


def _difficulty_for_index(index: int, total: int) -> str:
    fraction = index / max(total - 1, 1)
    if fraction < DIFFICULTY_RAMP_BREAKPOINTS[0]:
        return "easy"
    if fraction < DIFFICULTY_RAMP_BREAKPOINTS[1]:
        return "medium"
    return "hard"


def generate_test(
    topic_mastery: dict[str, float],
    problem_pool: list[dict],
    company_topic_weights: dict[str, float] | None = None,
    num_questions: int = 8,
    rng: random.Random | None = None,
) -> list[GeneratedQuestion]:
    rng = rng or random.Random()
    topics = select_topics(topic_mastery, company_topic_weights) or list(CORE_TOPICS)

    questions: list[GeneratedQuestion] = []
    used_refs: set[str] = set()

    for i in range(num_questions):
        difficulty = _difficulty_for_index(i, num_questions)
        topic = topics[i % len(topics)]

        candidates = [
            p
            for p in problem_pool
            if p["topic_name"] == topic
            and p["difficulty"] == difficulty
            and p["problem_ref"] not in used_refs
        ]
        if not candidates:
            candidates = [
                p
                for p in problem_pool
                if p["difficulty"] == difficulty and p["problem_ref"] not in used_refs
            ]
        if not candidates:
            continue

        chosen = rng.choice(candidates)
        used_refs.add(chosen["problem_ref"])
        questions.append(
            GeneratedQuestion(
                topic_name=chosen["topic_name"],
                difficulty=difficulty,
                problem_ref=chosen["problem_ref"],
                order_index=i,
            )
        )

    return questions
