export interface User {
  id: number;
  email: string;
  display_name: string | null;
  leetcode_username: string | null;
}

export interface ProfileSnapshot {
  id: number;
  username: string;
  easy_solved: number;
  medium_solved: number;
  hard_solved: number;
  acceptance_rate: number | null;
  contest_rating: number | null;
  active_days_90d: number;
  source: "live" | "manual";
  fetched_at: string;
}

export interface ScoreBreakdown {
  id: number;
  composite_score: number;
  volume_score: number;
  breadth_score: number;
  contest_score: number | null;
  consistency_score: number;
  quality_score: number | null;
  alignment_score: number | null;
  target_company: string | null;
  computed_at: string;
}

export type MasteryBucket = "strong" | "developing" | "weak";

export interface TopicStat {
  topic_name: string;
  solved_count: number;
  mastery_score: number;
  bucket: MasteryBucket;
}

export interface Company {
  id: number;
  name: string;
}

export interface GapItem {
  topic: string;
  mastery: number;
  bucket: MasteryBucket;
  company_weight: number;
  gap_score: number;
}

export interface TestQuestion {
  id: number;
  topic_name: string;
  difficulty: "easy" | "medium" | "hard";
  order_index: number;
  problem_ref: string;
}

export interface TestGenerateResponse {
  test_id: number;
  target_company: string | null;
  num_questions: number;
  question_index: number;
  current_question: TestQuestion;
}

export interface TestResult {
  test_id: number;
  score: number;
  time_taken_sec: number;
  weak_topics_after: string[];
}

export interface TestSubmitResponse {
  status: "in_progress" | "completed";
  question_index: number;
  num_questions: number;
  next_question: TestQuestion | null;
  result: TestResult | null;
}

export interface ReviewItem {
  id: number;
  problem_ref: string;
  topic_name: string;
  box: number;
  mastered: boolean;
  next_review_at: string;
}
