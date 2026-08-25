import {
  Company,
  GapItem,
  ProfileSnapshot,
  ReviewItem,
  ScoreBreakdown,
  TestGenerateResponse,
  TestResult,
  TestSubmitResponse,
  TopicStat,
  User,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ? JSON.stringify(body.detail) : detail;
    } catch {
      // ignore parse failure, fall back to statusText
    }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export { ApiError };

export function getUser(userId: number) {
  return request<User>(`/api/users/${userId}`);
}

export function upsertUser(email: string, displayName: string, leetcodeUsername: string) {
  return request<User>("/api/users", {
    method: "POST",
    body: JSON.stringify({
      email,
      display_name: displayName,
      leetcode_username: leetcodeUsername,
    }),
  });
}

export function fetchProfile(userId: number, username: string, targetCompany?: string | null) {
  const query = targetCompany ? `?target_company=${encodeURIComponent(targetCompany)}` : "";
  return request<ProfileSnapshot>(`/api/profile/fetch${query}`, {
    method: "POST",
    body: JSON.stringify({ user_id: userId, username }),
  });
}

export function manualImport(userId: number, username: string, csvText: string) {
  return request<ProfileSnapshot>("/api/profile/manual-import", {
    method: "POST",
    body: JSON.stringify({ user_id: userId, username, csv_text: csvText }),
  });
}

export function getLatestScore(userId: number) {
  return request<ScoreBreakdown>(`/api/profile/${userId}/score`);
}

export function getScoreHistory(userId: number) {
  return request<ScoreBreakdown[]>(`/api/profile/${userId}/history`);
}

export function getTopics(userId: number) {
  return request<TopicStat[]>(`/api/profile/${userId}/topics`);
}

export function listCompanies() {
  return request<Company[]>("/api/companies");
}

export function getRecommendations(userId: number, targetCompany: string) {
  return request<GapItem[]>("/api/recommendations", {
    method: "POST",
    body: JSON.stringify({ user_id: userId, target_company: targetCompany }),
  });
}

export function generateTest(userId: number, targetCompany: string | null, numQuestions = 8) {
  return request<TestGenerateResponse>("/api/tests/generate", {
    method: "POST",
    body: JSON.stringify({ user_id: userId, target_company: targetCompany, num_questions: numQuestions }),
  });
}

export function submitAnswer(
  testId: number,
  questionId: number,
  correct: boolean,
  timeTakenSec: number,
) {
  return request<TestSubmitResponse>(`/api/tests/${testId}/submit`, {
    method: "POST",
    body: JSON.stringify({ question_id: questionId, correct, time_taken_sec: timeTakenSec }),
  });
}

export function getTestResults(testId: number) {
  return request<TestResult>(`/api/tests/${testId}/results`);
}

export function getResumeBullets(userId: number) {
  return request<{ bullets: string[] }>(`/api/profile/${userId}/resume-bullets`);
}

export function getReviewQueue(userId: number) {
  return request<ReviewItem[]>(`/api/review/${userId}/queue`);
}

export function submitReview(itemId: number, correct: boolean) {
  return request<ReviewItem>(`/api/review/${itemId}/submit`, {
    method: "POST",
    body: JSON.stringify({ correct }),
  });
}
