"""Adaptive difficulty controller for the live mock test.

Implemented as a small, swappable bounded step-adjustment state machine
rather than a full IRT/ELO model -- sufficient for this project's scope per
spec §9, but isolated behind this module so a more rigorous model can
replace it later without touching the test-taking flow.
"""

from dataclasses import dataclass

DIFFICULTY_LEVELS = ["easy", "medium", "hard"]
FAST_ANSWER_SECONDS = 300  # answered within 5 minutes counts as "fast"


@dataclass
class AdaptiveState:
    difficulty_index: int = 0  # index into DIFFICULTY_LEVELS

    @property
    def difficulty(self) -> str:
        return DIFFICULTY_LEVELS[self.difficulty_index]


def next_difficulty(state: AdaptiveState, correct: bool, time_taken_sec: int) -> AdaptiveState:
    """correct + fast -> step up. correct + slow -> hold. incorrect -> step down."""
    index = state.difficulty_index

    if correct and time_taken_sec <= FAST_ANSWER_SECONDS:
        index = min(index + 1, len(DIFFICULTY_LEVELS) - 1)
    elif not correct:
        index = max(index - 1, 0)
    # correct-but-slow: hold difficulty (index unchanged)

    return AdaptiveState(difficulty_index=index)
