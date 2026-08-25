"""Leitner-style spaced-repetition scheduling for problems the user got
wrong. A missed problem re-enters at box 0; each correct review advances it
a box (longer interval) until it falls off the end and is considered
mastered; any incorrect review resets it to box 0.

Pure function, no DB access, so the schedule itself is directly testable
separate from persistence (app/review_service.py).
"""

BOX_INTERVALS_DAYS = [1, 3, 7, 14, 30]


def next_box_state(box: int, correct: bool) -> tuple[int, int, bool]:
    """Returns (new_box, interval_days_until_next_review, mastered)."""
    if not correct:
        return 0, BOX_INTERVALS_DAYS[0], False

    new_box = box + 1
    if new_box >= len(BOX_INTERVALS_DAYS):
        return new_box, 0, True

    return new_box, BOX_INTERVALS_DAYS[new_box], False
