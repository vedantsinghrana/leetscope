import pytest

from app.ingestion.manual_import import ManualImportError, parse_manual_csv

VALID_CSV = """easy_solved,medium_solved,hard_solved,total_submissions,accepted_submissions,contest_rating,contest_attended,active_days_90d,topic_name,topic_solved_count
50,30,5,120,85,1650,4,20,arrays,15
,,,,,,,,graphs,3
"""


def test_parse_manual_csv_reads_first_row_summary_fields():
    profile = parse_manual_csv(VALID_CSV, "tester")
    assert profile.easy_solved == 50
    assert profile.medium_solved == 30
    assert profile.hard_solved == 5
    assert profile.contest_rating == 1650
    assert profile.source == "manual"


def test_parse_manual_csv_computes_acceptance_rate():
    profile = parse_manual_csv(VALID_CSV, "tester")
    assert profile.acceptance_rate == pytest.approx(85 / 120)


def test_parse_manual_csv_reads_all_topic_rows():
    profile = parse_manual_csv(VALID_CSV, "tester")
    topics = {s.topic_name: s.solved_count for s in profile.topic_stats}
    assert topics == {"arrays": 15, "graphs": 3}


def test_parse_manual_csv_rejects_unknown_topic():
    csv_text = "easy_solved,medium_solved,hard_solved,topic_name,topic_solved_count\n1,1,1,not_a_real_topic,5\n"
    with pytest.raises(ManualImportError):
        parse_manual_csv(csv_text, "tester")


def test_parse_manual_csv_rejects_missing_required_columns():
    with pytest.raises(ManualImportError):
        parse_manual_csv("foo,bar\n1,2\n", "tester")


def test_parse_manual_csv_rejects_empty_csv():
    with pytest.raises(ManualImportError):
        parse_manual_csv("", "tester")
