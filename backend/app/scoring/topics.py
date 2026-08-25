"""Core DSA topic taxonomy shared by scoring, recommendations, and test generation."""

CORE_TOPICS = [
    "arrays",
    "strings",
    "hashing",
    "two_pointers",
    "sliding_window",
    "stacks_queues",
    "linked_lists",
    "trees",
    "graphs",
    "heaps",
    "greedy",
    "backtracking",
    "dynamic_programming",
    "binary_search",
    "bit_manipulation",
    "intervals",
    "tries",
    "union_find",
    "math",
    "design",
]

# LeetCode's own tag slugs (from tagProblemCounts) rolled up into our 20 core
# topics. A problem can carry several sub-tags that map to the same core
# topic (e.g. "tree" and "binary-tree"), so callers should take the MAX
# across a core topic's sub-tags rather than summing, to avoid double-counting.
TAG_SLUG_TO_CORE_TOPIC: dict[str, str] = {
    "array": "arrays",
    "matrix": "arrays",
    "string": "strings",
    "string-matching": "strings",
    "rolling-hash": "strings",
    "hash-table": "hashing",
    "hash-function": "hashing",
    "counting": "hashing",
    "two-pointers": "two_pointers",
    "sliding-window": "sliding_window",
    "stack": "stacks_queues",
    "queue": "stacks_queues",
    "monotonic-stack": "stacks_queues",
    "monotonic-queue": "stacks_queues",
    "linked-list": "linked_lists",
    "doubly-linked-list": "linked_lists",
    "tree": "trees",
    "binary-tree": "trees",
    "binary-search-tree": "trees",
    "binary-indexed-tree": "trees",
    "segment-tree": "trees",
    "graph": "graphs",
    "depth-first-search": "graphs",
    "breadth-first-search": "graphs",
    "topological-sort": "graphs",
    "shortest-path": "graphs",
    "minimum-spanning-tree": "graphs",
    "strongly-connected-component": "graphs",
    "heap-priority-queue": "heaps",
    "greedy": "greedy",
    "backtracking": "backtracking",
    "dynamic-programming": "dynamic_programming",
    "memoization": "dynamic_programming",
    "divide-and-conquer": "dynamic_programming",
    "binary-search": "binary_search",
    "bit-manipulation": "bit_manipulation",
    "bitmask": "bit_manipulation",
    "interval": "intervals",
    "merge-intervals": "intervals",
    "trie": "tries",
    "union-find": "union_find",
    "math": "math",
    "number-theory": "math",
    "combinatorics": "math",
    "geometry": "math",
    "randomized": "math",
    "probability-and-statistics": "math",
    "game-theory": "math",
    "design": "design",
    "iterator": "design",
    "data-stream": "design",
    "ordered-set": "design",
}

# Solved-count threshold in a topic to count it toward "breadth".
BREADTH_THRESHOLD = 3

# Solved-count considered "full mastery" (mastery_score = solved / target, capped at 1.0).
DEFAULT_TOPIC_TARGET = 10

STRONG_THRESHOLD = 0.8
DEVELOPING_THRESHOLD = 0.4


def mastery_bucket(mastery_score: float) -> str:
    if mastery_score >= STRONG_THRESHOLD:
        return "strong"
    if mastery_score >= DEVELOPING_THRESHOLD:
        return "developing"
    return "weak"


def compute_mastery(solved_count: int, target: int = DEFAULT_TOPIC_TARGET) -> float:
    if target <= 0:
        return 0.0
    return min(solved_count / target, 1.0)
