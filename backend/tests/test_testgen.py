import random

from app.scoring.topics import CORE_TOPICS
from app.testgen.adaptive import AdaptiveState, DIFFICULTY_LEVELS, next_difficulty
from app.testgen.generator import generate_test, select_topics


def full_mastery(overrides: dict[str, float]) -> dict[str, float]:
    """Fills in all CORE_TOPICS at a comfortable default, like the real
    topic_mastery_map does, so unmentioned topics don't spuriously tie with
    the topics under test at mastery 0.0."""
    mastery = {topic: 0.6 for topic in CORE_TOPICS}
    mastery.update(overrides)
    return mastery


def make_pool():
    pool = []
    for topic in ("graphs", "trees", "arrays", "dynamic_programming"):
        for difficulty in ("easy", "medium", "hard"):
            for i in range(2):
                pool.append(
                    {
                        "topic_name": topic,
                        "difficulty": difficulty,
                        "problem_ref": f"{topic}-{difficulty}-{i}",
                    }
                )
    return pool


def test_select_topics_prioritizes_weakest():
    mastery = full_mastery({"graphs": 0.0, "trees": 0.1, "arrays": 0.9, "dynamic_programming": 0.9})
    topics = select_topics(mastery, None, weak_count=2)
    assert set(topics) == {"graphs", "trees"}


def test_select_topics_unions_with_company_focus():
    mastery = full_mastery({"graphs": 0.0, "trees": 0.9, "arrays": 0.9, "dynamic_programming": 0.9})
    company_weights = {"dynamic_programming": 10}
    topics = select_topics(mastery, company_weights, weak_count=1, company_top_n=1)
    assert "graphs" in topics
    assert "dynamic_programming" in topics


def test_generate_test_ramps_difficulty():
    pool = make_pool()
    mastery = {"graphs": 0.0}
    questions = generate_test(mastery, pool, num_questions=9, rng=random.Random(42))
    difficulties = [q.difficulty for q in questions]
    assert difficulties[0] == "easy"
    assert difficulties[-1] == "hard"


def test_generate_test_avoids_duplicate_problems():
    pool = make_pool()
    mastery = {"graphs": 0.0}
    questions = generate_test(mastery, pool, num_questions=6, rng=random.Random(1))
    refs = [q.problem_ref for q in questions]
    assert len(refs) == len(set(refs))


def test_generate_test_empty_pool_returns_no_questions():
    assert generate_test({}, [], num_questions=5) == []


def test_adaptive_correct_and_fast_steps_up():
    state = AdaptiveState(difficulty_index=0)
    new_state = next_difficulty(state, correct=True, time_taken_sec=60)
    assert new_state.difficulty == "medium"


def test_adaptive_correct_but_slow_holds():
    state = AdaptiveState(difficulty_index=1)
    new_state = next_difficulty(state, correct=True, time_taken_sec=600)
    assert new_state.difficulty == "medium"


def test_adaptive_incorrect_steps_down():
    state = AdaptiveState(difficulty_index=1)
    new_state = next_difficulty(state, correct=False, time_taken_sec=60)
    assert new_state.difficulty == "easy"


def test_adaptive_bounded_at_extremes():
    top = AdaptiveState(difficulty_index=len(DIFFICULTY_LEVELS) - 1)
    assert next_difficulty(top, correct=True, time_taken_sec=10).difficulty == "hard"

    bottom = AdaptiveState(difficulty_index=0)
    assert next_difficulty(bottom, correct=False, time_taken_sec=10).difficulty == "easy"
