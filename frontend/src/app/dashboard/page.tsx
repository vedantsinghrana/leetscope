"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import {
  ApiError,
  fetchProfile,
  getLatestScore,
  getRecommendations,
  getResumeBullets,
  getScoreHistory,
  getTopics,
  getUser,
  listCompanies,
  manualImport,
} from "@/lib/api";
import { getStoredUserId } from "@/lib/session";
import { Company, GapItem, ScoreBreakdown as ScoreBreakdownType, TopicStat, User } from "@/lib/types";
import Navbar from "@/components/Navbar";
import ScoreBreakdown from "@/components/ScoreBreakdown";
import TopicMasteryBars from "@/components/TopicMasteryBars";
import HistoryChart from "@/components/HistoryChart";
import GapAnalysis from "@/components/GapAnalysis";
import ResumeBullets from "@/components/ResumeBullets";

export default function DashboardPage() {
  const router = useRouter();
  const [userId, setUserId] = useState<number | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [score, setScore] = useState<ScoreBreakdownType | null>(null);
  const [history, setHistory] = useState<ScoreBreakdownType[]>([]);
  const [topics, setTopics] = useState<TopicStat[]>([]);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [targetCompany, setTargetCompany] = useState<string>("");
  const [gaps, setGaps] = useState<GapItem[] | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [needsManualImport, setNeedsManualImport] = useState(false);
  const [csvText, setCsvText] = useState("");
  const [loading, setLoading] = useState(false);
  const [resumeBullets, setResumeBullets] = useState<string[]>([]);

  const loadDashboardData = useCallback(async (uid: number) => {
    const [scoreResult, historyResult, topicsResult, bulletsResult] = await Promise.allSettled([
      getLatestScore(uid),
      getScoreHistory(uid),
      getTopics(uid),
      getResumeBullets(uid),
    ]);
    if (scoreResult.status === "fulfilled") setScore(scoreResult.value);
    if (historyResult.status === "fulfilled") setHistory(historyResult.value);
    if (topicsResult.status === "fulfilled") setTopics(topicsResult.value);
    if (bulletsResult.status === "fulfilled") setResumeBullets(bulletsResult.value.bullets);
  }, []);

  useEffect(() => {
    const uid = getStoredUserId();
    if (uid === null) {
      router.push("/");
      return;
    }
    // Deliberately deferred to an effect rather than a lazy initial state:
    // localStorage is unavailable during SSR, so setting this synchronously
    // at render time would mismatch the server-rendered HTML.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setUserId(uid);

    getUser(uid).then(setUser).catch(() => router.push("/"));
    listCompanies().then(setCompanies).catch(() => {});
    loadDashboardData(uid);
  }, [router, loadDashboardData]);

  async function handleRefresh() {
    if (!userId || !user?.leetcode_username) return;
    setLoading(true);
    setError(null);
    setStatus("Fetching your LeetCode profile...");
    try {
      await fetchProfile(userId, user.leetcode_username, targetCompany || null);
      setStatus("Profile updated.");
      setNeedsManualImport(false);
      await loadDashboardData(userId);
      if (targetCompany) await loadGaps(userId, targetCompany);
    } catch (err) {
      if (err instanceof ApiError && (err.status === 503 || err.status === 429)) {
        setError(`${err.message} — you can import your stats manually below.`);
        setNeedsManualImport(true);
      } else {
        setError(err instanceof ApiError ? err.message : "Failed to fetch profile");
      }
    } finally {
      setLoading(false);
      setStatus(null);
    }
  }

  async function handleManualImport() {
    if (!userId || !user?.leetcode_username || !csvText.trim()) return;
    setLoading(true);
    setError(null);
    try {
      await manualImport(userId, user.leetcode_username, csvText);
      setNeedsManualImport(false);
      setCsvText("");
      await loadDashboardData(userId);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to import CSV");
    } finally {
      setLoading(false);
    }
  }

  async function loadGaps(uid: number, company: string) {
    try {
      const items = await getRecommendations(uid, company);
      setGaps(items);
    } catch {
      setGaps(null);
    }
  }

  async function handleCompanyChange(company: string) {
    setTargetCompany(company);
    setGaps(null);
    if (userId && company) await loadGaps(userId, company);
  }

  if (!userId) return null;

  return (
    <div className="flex min-h-full flex-1 flex-col bg-slate-50">
      <Navbar />
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-6 px-6 py-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-xl font-bold text-slate-900">
              {user?.display_name || user?.leetcode_username || "Your"} dashboard
            </h1>
            <p className="text-sm text-slate-500">LeetCode: {user?.leetcode_username}</p>
          </div>

          <div className="flex items-center gap-3">
            <select
              value={targetCompany}
              onChange={(e) => handleCompanyChange(e.target.value)}
              className="rounded-md border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="">No target company</option>
              {companies.map((c) => (
                <option key={c.id} value={c.name}>
                  {c.name}
                </option>
              ))}
            </select>
            <button
              onClick={handleRefresh}
              disabled={loading}
              className="rounded-md bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700 disabled:opacity-50"
            >
              {loading ? "Working..." : "Refresh from LeetCode"}
            </button>
          </div>
        </div>

        {status && <p className="text-sm text-slate-500">{status}</p>}
        {error && <p className="text-sm text-red-600">{error}</p>}

        {needsManualImport && (
          <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
            <p className="text-sm font-medium text-amber-800">Manual import fallback</p>
            <p className="mt-1 text-xs text-amber-700">
              Paste a CSV (columns: easy_solved, medium_solved, hard_solved, total_submissions,
              accepted_submissions, contest_rating, contest_attended, active_days_90d, topic_name,
              topic_solved_count — one row per topic).
            </p>
            <textarea
              value={csvText}
              onChange={(e) => setCsvText(e.target.value)}
              rows={5}
              className="mt-2 w-full rounded-md border border-amber-300 p-2 font-mono text-xs"
              placeholder="easy_solved,medium_solved,hard_solved,...&#10;50,30,5,...,arrays,15"
            />
            <button
              onClick={handleManualImport}
              disabled={loading}
              className="mt-2 rounded-md bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-700 disabled:opacity-50"
            >
              Import CSV
            </button>
          </div>
        )}

        {score ? (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <ScoreBreakdown score={score} />
            <TopicMasteryBars topics={topics} />
            {targetCompany && gaps && <GapAnalysis company={targetCompany} gaps={gaps} />}
            <HistoryChart history={history} />
            <ResumeBullets bullets={resumeBullets} />
          </div>
        ) : (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
            No analysis yet. Click &ldquo;Refresh from LeetCode&rdquo; to run your first readiness
            check.
          </div>
        )}
      </main>
    </div>
  );
}
