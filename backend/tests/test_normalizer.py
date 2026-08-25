import json
import time

from app.ingestion.normalizer import _active_days_in_window, normalize_raw_profile


def make_raw(
    easy=10,
    medium=5,
    hard=1,
    total_all=20,
    ac_all=16,
    rating=1850.0,
    global_ranking=12345,
    attended=8,
    calendar=None,
):
    return {
        "matchedUser": {
            "username": "tester",
            "submitStats": {
                "acSubmissionNum": [
                    {"difficulty": "All", "count": ac_all, "submissions": ac_all + 5},
                    {"difficulty": "Easy", "count": easy, "submissions": easy},
                    {"difficulty": "Medium", "count": medium, "submissions": medium},
                    {"difficulty": "Hard", "count": hard, "submissions": hard},
                ],
                "totalSubmissionNum": [
                    {"difficulty": "All", "count": total_all, "submissions": total_all + 10},
                ],
            },
            "tagProblemCounts": {
                "fundamental": [{"tagName": "Array", "tagSlug": "array", "problemsSolved": 12}],
                "intermediate": [{"tagName": "Tree", "tagSlug": "tree", "problemsSolved": 4},
                                  {"tagName": "Binary Tree", "tagSlug": "binary-tree", "problemsSolved": 7}],
                "advanced": [{"tagName": "Trie", "tagSlug": "trie", "problemsSolved": 2}],
            },
            "userCalendar": {"submissionCalendar": json.dumps(calendar or {})},
        },
        "userContestRanking": {
            "rating": rating,
            "globalRanking": global_ranking,
            "attendedContestsCount": attended,
            "topPercentage": 15.0,
        },
    }


def test_normalize_maps_difficulty_counts():
    profile = normalize_raw_profile(make_raw(easy=10, medium=5, hard=1), "tester")
    assert profile.easy_solved == 10
    assert profile.medium_solved == 5
    assert profile.hard_solved == 1


def test_normalize_computes_acceptance_rate():
    profile = normalize_raw_profile(make_raw(total_all=20, ac_all=16), "tester")
    assert profile.acceptance_rate == 0.8


def test_normalize_acceptance_rate_none_when_no_submissions():
    profile = normalize_raw_profile(make_raw(total_all=0, ac_all=0), "tester")
    assert profile.acceptance_rate is None


def test_normalize_maps_contest_fields():
    profile = normalize_raw_profile(make_raw(rating=2000, attended=12), "tester")
    assert profile.contest_rating == 2000
    assert profile.contest_attended == 12


def test_normalize_missing_contest_ranking_is_none():
    raw = make_raw()
    raw["userContestRanking"] = None
    profile = normalize_raw_profile(raw, "tester")
    assert profile.contest_rating is None
    assert profile.contest_attended == 0


def test_normalize_takes_max_across_overlapping_subtags_for_trees():
    # "tree" (4) and "binary-tree" (7) both roll up to "trees" -- should take
    # the max, not the sum, to avoid double-counting a problem tagged with both.
    profile = normalize_raw_profile(make_raw(), "tester")
    trees_stat = next(s for s in profile.topic_stats if s.topic_name == "trees")
    assert trees_stat.solved_count == 7


def test_normalize_unmapped_tags_are_dropped():
    raw = make_raw()
    raw["matchedUser"]["tagProblemCounts"]["advanced"].append(
        {"tagName": "Some New Tag", "tagSlug": "some-new-tag", "problemsSolved": 3}
    )
    profile = normalize_raw_profile(raw, "tester")
    assert all(s.topic_name != "some-new-tag" for s in profile.topic_stats)


def test_active_days_in_window_counts_recent_days_only():
    now = time.time()
    calendar = {
        str(int(now - 10 * 86400)): 3,  # within 90d
        str(int(now - 200 * 86400)): 5,  # outside window
        str(int(now - 1 * 86400)): 0,  # zero submissions, doesn't count
    }
    assert _active_days_in_window(json.dumps(calendar)) == 1


def test_active_days_in_window_handles_malformed_json():
    assert _active_days_in_window("not json") == 0
    assert _active_days_in_window("") == 0
