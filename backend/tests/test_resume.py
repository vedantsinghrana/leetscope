from app.scoring.resume import MAX_BULLETS, generate_resume_bullets
from app.scoring.topics import CORE_TOPICS


def test_empty_profile_yields_no_bullets():
    bullets = generate_resume_bullets(0, 0, 0, None, None, 0.0, {})
    assert bullets == []


def test_volume_bullet_includes_counts_and_acceptance_rate():
    bullets = generate_resume_bullets(50, 30, 5, 0.82, None, 40.0, {})
    assert any("50 Easy, 30 Medium, 5 Hard" in b for b in bullets)
    assert any("82%" in b for b in bullets)


def test_volume_bullet_omits_acceptance_rate_when_missing():
    bullets = generate_resume_bullets(10, 5, 1, None, None, 20.0, {})
    assert not any("acceptance" in b for b in bullets)


def test_contest_bullet_only_when_rated():
    unrated = generate_resume_bullets(10, 5, 1, None, None, 20.0, {})
    assert not any("contest rating" in b for b in unrated)

    rated = generate_resume_bullets(10, 5, 1, None, 1950, 20.0, {})
    assert any("1950" in b for b in rated)


def test_contest_bullet_includes_percentile_when_given():
    bullets = generate_resume_bullets(10, 5, 1, None, 1950, 20.0, {}, contest_percentile=8.4)
    assert any("top 8%" in b for b in bullets)


def test_topic_strength_bullet_lists_strong_topics_only():
    mastery = {"graphs": 0.9, "trees": 0.85, "arrays": 0.2}
    bullets = generate_resume_bullets(10, 5, 1, None, None, 20.0, mastery)
    strength_bullet = next(b for b in bullets if "proficiency" in b)
    assert "graphs" in strength_bullet
    assert "trees" in strength_bullet
    assert "arrays" not in strength_bullet


def test_topic_strength_bullet_absent_when_no_strong_topics():
    mastery = {t: 0.1 for t in CORE_TOPICS}
    bullets = generate_resume_bullets(10, 5, 1, None, None, 20.0, mastery)
    assert not any("proficiency" in b for b in bullets)


def test_readiness_bullet_only_above_threshold():
    low = generate_resume_bullets(10, 5, 1, None, None, 50.0, {})
    assert not any("readiness score" in b for b in low)

    high = generate_resume_bullets(10, 5, 1, None, None, 85.0, {})
    assert any("readiness score of 85" in b for b in high)


def test_bullet_count_capped_at_max():
    mastery = {"graphs": 0.9, "trees": 0.9}
    bullets = generate_resume_bullets(50, 30, 5, 0.9, 2000, 90.0, mastery, contest_percentile=5)
    assert len(bullets) <= MAX_BULLETS


def test_bullets_return_at_least_two_for_a_typical_profile():
    mastery = {"graphs": 0.9, "trees": 0.9}
    bullets = generate_resume_bullets(50, 30, 5, 0.9, 1800, 65.0, mastery)
    assert len(bullets) >= 2
