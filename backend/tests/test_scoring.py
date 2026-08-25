from app.ingestion.schema import NormalizedProfile, NormalizedTopicStat
from app.scoring.engine import (
    BASE_WEIGHTS,
    alignment_subscore,
    breadth_subscore,
    compute_score,
    consistency_subscore,
    contest_subscore,
    quality_subscore,
    redistribute_weights,
    topic_mastery_map,
    volume_subscore,
)
from app.scoring.topics import CORE_TOPICS, DEFAULT_TOPIC_TARGET, mastery_bucket


def make_profile(**overrides) -> NormalizedProfile:
    defaults = dict(
        username="tester",
        easy_solved=0,
        medium_solved=0,
        hard_solved=0,
        acceptance_rate=None,
        contest_rating=None,
        contest_global_ranking=None,
        contest_attended=0,
        active_days_90d=0,
        topic_stats=[],
        source="live",
    )
    defaults.update(overrides)
    return NormalizedProfile(**defaults)


def test_volume_subscore_clips_at_one():
    assert volume_subscore(easy=1000, medium=1000, hard=1000) == 1.0


def test_volume_subscore_zero_when_nothing_solved():
    assert volume_subscore(0, 0, 0) == 0.0


def test_volume_subscore_weights_difficulty():
    # 10 easy (weight 1) vs 10 medium (weight 3): medium should score higher
    assert volume_subscore(10, 0, 0) < volume_subscore(0, 10, 0)
    assert volume_subscore(0, 10, 0) < volume_subscore(0, 0, 10)


def test_breadth_subscore_full_coverage():
    counts = {topic: 10 for topic in CORE_TOPICS}
    assert breadth_subscore(counts) == 1.0


def test_breadth_subscore_no_coverage():
    assert breadth_subscore({}) == 0.0


def test_breadth_subscore_partial_respects_threshold():
    # below BREADTH_THRESHOLD doesn't count
    counts = {"arrays": 1, "strings": 5}
    score = breadth_subscore(counts)
    assert score == 1 / len(CORE_TOPICS)


def test_contest_subscore_none_when_unrated():
    assert contest_subscore(None) is None


def test_contest_subscore_clips_and_scales():
    assert contest_subscore(1200) == 0.0
    assert contest_subscore(2700) == 1.0
    assert contest_subscore(3000) == 1.0  # clipped
    assert 0 < contest_subscore(1950) < 1


def test_contest_subscore_blends_percentile():
    rating_only = contest_subscore(1950)
    blended = contest_subscore(1950, percentile=10)  # top 10% -> strong percentile component
    assert blended != rating_only


def test_consistency_subscore():
    assert consistency_subscore(90) == 1.0
    assert consistency_subscore(45) == 0.5
    assert consistency_subscore(0) == 0.0
    assert consistency_subscore(180) == 1.0  # clipped


def test_quality_subscore_none_when_missing():
    assert quality_subscore(None) is None


def test_quality_subscore_passes_through_rate():
    assert quality_subscore(0.75) == 0.75


def test_alignment_subscore_none_without_company():
    assert alignment_subscore({}, None) is None


def test_alignment_subscore_full_when_all_targets_met():
    weights = {"graphs": 10, "trees": 8}
    counts = {"graphs": DEFAULT_TOPIC_TARGET, "trees": DEFAULT_TOPIC_TARGET}
    assert alignment_subscore(counts, weights) == 1.0


def test_alignment_subscore_zero_when_nothing_solved_in_weighted_topics():
    weights = {"graphs": 10, "trees": 8}
    assert alignment_subscore({}, weights) == 0.0


def test_redistribute_weights_sums_to_one():
    raw = {k: 0.5 for k in BASE_WEIGHTS}
    weights = redistribute_weights(BASE_WEIGHTS, raw)
    assert abs(sum(weights.values()) - sum(BASE_WEIGHTS.values())) < 1e-9


def test_redistribute_weights_zeroes_out_inactive_and_preserves_total():
    raw = dict.fromkeys(BASE_WEIGHTS, 0.5)
    raw["alignment"] = None
    weights = redistribute_weights(BASE_WEIGHTS, raw)
    assert weights["alignment"] == 0.0
    assert abs(sum(weights.values()) - sum(BASE_WEIGHTS.values())) < 1e-9
    # the freed-up weight should be redistributed proportionally, not lost
    assert weights["volume"] > BASE_WEIGHTS["volume"]


def test_compute_score_no_company_redistributes_alignment_weight():
    profile = make_profile(
        easy_solved=50,
        medium_solved=50,
        hard_solved=10,
        acceptance_rate=0.6,
        contest_rating=1800,
        active_days_90d=30,
        topic_stats=[NormalizedTopicStat(topic_name=t, solved_count=5) for t in CORE_TOPICS],
    )
    breakdown = compute_score(profile)
    assert breakdown.alignment is None
    assert 0 <= breakdown.composite <= 100
    assert abs(sum(breakdown.weights_used.values()) - sum(BASE_WEIGHTS.values())) < 1e-9


def test_compute_score_perfect_profile_scores_near_100():
    profile = make_profile(
        easy_solved=100,
        medium_solved=300,
        hard_solved=100,
        acceptance_rate=1.0,
        contest_rating=2700,
        active_days_90d=90,
        topic_stats=[NormalizedTopicStat(topic_name=t, solved_count=20) for t in CORE_TOPICS],
    )
    breakdown = compute_score(profile)
    assert breakdown.composite > 95


def test_compute_score_empty_profile_scores_zero():
    profile = make_profile()
    breakdown = compute_score(profile)
    assert breakdown.composite == 0.0


def test_compute_score_with_company_activates_alignment():
    profile = make_profile(
        easy_solved=20,
        medium_solved=20,
        hard_solved=5,
        topic_stats=[NormalizedTopicStat(topic_name="graphs", solved_count=10)],
    )
    breakdown = compute_score(profile, target_company_topic_weights={"graphs": 10})
    assert breakdown.alignment == 1.0


def test_topic_mastery_map_covers_all_core_topics():
    profile = make_profile(topic_stats=[NormalizedTopicStat(topic_name="arrays", solved_count=5)])
    mastery = topic_mastery_map(profile)
    assert set(mastery.keys()) == set(CORE_TOPICS)
    assert mastery["arrays"] == 0.5
    assert mastery["graphs"] == 0.0


def test_mastery_bucket_thresholds():
    assert mastery_bucket(0.9) == "strong"
    assert mastery_bucket(0.8) == "strong"
    assert mastery_bucket(0.79) == "developing"
    assert mastery_bucket(0.4) == "developing"
    assert mastery_bucket(0.39) == "weak"
    assert mastery_bucket(0.0) == "weak"
