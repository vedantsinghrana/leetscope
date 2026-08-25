from app.recommendation.gap_analysis import analyze_gap


def test_analyze_gap_empty_without_company_weights():
    assert analyze_gap({"graphs": 0.1}, {}) == []


def test_analyze_gap_filters_to_weak_and_developing_by_default():
    mastery = {"graphs": 0.9, "trees": 0.1, "arrays": 0.5}
    weights = {"graphs": 10, "trees": 10, "arrays": 10}
    items = analyze_gap(mastery, weights)
    topics = {item.topic for item in items}
    assert "graphs" not in topics  # strong, excluded
    assert "trees" in topics  # weak
    assert "arrays" in topics  # developing


def test_analyze_gap_ranks_by_gap_score_descending():
    mastery = {"graphs": 0.0, "trees": 0.3}
    weights = {"graphs": 10, "trees": 10}
    items = analyze_gap(mastery, weights)
    assert items[0].topic == "graphs"  # lower mastery + equal weight -> bigger gap
    assert items[0].gap_score >= items[1].gap_score


def test_analyze_gap_weighs_company_relevance():
    # equal mastery, but "graphs" matters much more to this company
    mastery = {"graphs": 0.2, "trees": 0.2}
    weights = {"graphs": 10, "trees": 1}
    items = analyze_gap(mastery, weights)
    assert items[0].topic == "graphs"


def test_analyze_gap_ignores_topics_with_zero_company_weight():
    mastery = {"graphs": 0.1, "trees": 0.1}
    weights = {"graphs": 10, "trees": 0}
    items = analyze_gap(mastery, weights)
    assert {item.topic for item in items} == {"graphs"}


def test_analyze_gap_missing_topics_default_to_zero_mastery():
    weights = {"graphs": 10}
    items = analyze_gap({}, weights)
    assert items[0].mastery == 0.0
    assert items[0].bucket == "weak"


def test_analyze_gap_can_include_strong_topics_when_requested():
    mastery = {"graphs": 0.9}
    weights = {"graphs": 10}
    items = analyze_gap(mastery, weights, include_buckets=("strong", "developing", "weak"))
    assert len(items) == 1
    assert items[0].bucket == "strong"
    assert items[0].gap_score == 0.0 or items[0].gap_score < 0.2
