"""Internal normalized profile schema. Every ingestion path (live fetch or
manual import) must produce this shape — the rest of the app never sees the
raw LeetCode response or a raw CSV row.
"""

from dataclasses import dataclass, field


@dataclass
class NormalizedTopicStat:
    topic_name: str
    solved_count: int


@dataclass
class NormalizedProfile:
    username: str
    easy_solved: int
    medium_solved: int
    hard_solved: int
    acceptance_rate: float | None
    contest_rating: float | None
    contest_global_ranking: int | None
    contest_attended: int
    active_days_90d: int
    topic_stats: list[NormalizedTopicStat] = field(default_factory=list)
    source: str = "live"  # "live" | "manual"
