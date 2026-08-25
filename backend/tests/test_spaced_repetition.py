from app.testgen.spaced_repetition import BOX_INTERVALS_DAYS, next_box_state


def test_incorrect_resets_to_box_zero():
    box, interval, mastered = next_box_state(3, correct=False)
    assert box == 0
    assert interval == BOX_INTERVALS_DAYS[0]
    assert mastered is False


def test_correct_advances_one_box():
    box, interval, mastered = next_box_state(0, correct=True)
    assert box == 1
    assert interval == BOX_INTERVALS_DAYS[1]
    assert mastered is False


def test_correct_intervals_grow_with_box():
    _, interval_early, _ = next_box_state(0, correct=True)
    _, interval_later, _ = next_box_state(2, correct=True)
    assert interval_later > interval_early


def test_reaching_final_box_marks_mastered():
    last_box = len(BOX_INTERVALS_DAYS) - 1
    box, interval, mastered = next_box_state(last_box, correct=True)
    assert mastered is True
    assert box == len(BOX_INTERVALS_DAYS)


def test_mastered_has_no_further_interval():
    last_box = len(BOX_INTERVALS_DAYS) - 1
    _, interval, mastered = next_box_state(last_box, correct=True)
    assert mastered is True
    assert interval == 0
