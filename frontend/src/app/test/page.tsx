"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError, generateTest, listCompanies, submitAnswer } from "@/lib/api";
import { getStoredUserId } from "@/lib/session";
import { Company, TestQuestion, TestResult } from "@/lib/types";
import Navbar from "@/components/Navbar";

const DIFFICULTY_COLOR: Record<string, string> = {
  easy: "bg-emerald-100 text-emerald-700",
  medium: "bg-amber-100 text-amber-700",
  hard: "bg-rose-100 text-rose-700",
};

function formatTopicName(name: string): string {
  return name
    .split("_")
    .map((w) => w[0].toUpperCase() + w.slice(1))
    .join(" ");
}

export default function TestPage() {
  const router = useRouter();
  const [userId, setUserId] = useState<number | null>(null);
  const [companies, setCompanies] = useState<Company[]>([]);
  const [targetCompany, setTargetCompany] = useState("");
  const [numQuestions, setNumQuestions] = useState(8);

  const [testId, setTestId] = useState<number | null>(null);
  const [totalQuestions, setTotalQuestions] = useState(numQuestions);
  const [questionIndex, setQuestionIndex] = useState(0);
  const [question, setQuestion] = useState<TestQuestion | null>(null);
  const [questionStartedAt, setQuestionStartedAt] = useState<number | null>(null);
  const [result, setResult] = useState<TestResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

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
    listCompanies().then(setCompanies).catch(() => {});
  }, [router]);

  async function handleStart() {
    if (!userId) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await generateTest(userId, targetCompany || null, numQuestions);
      setTestId(res.test_id);
      setTotalQuestions(res.num_questions);
      setQuestionIndex(res.question_index);
      setQuestion(res.current_question);
      setQuestionStartedAt(Date.now());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to generate test");
    } finally {
      setLoading(false);
    }
  }

  async function handleAnswer(correct: boolean) {
    if (!testId || !question || !questionStartedAt) return;
    setLoading(true);
    setError(null);
    const timeTakenSec = Math.max(1, Math.round((Date.now() - questionStartedAt) / 1000));
    try {
      const res = await submitAnswer(testId, question.id, correct, timeTakenSec);
      setQuestionIndex(res.question_index);
      if (res.status === "completed" && res.result) {
        setResult(res.result);
        setQuestion(null);
      } else if (res.next_question) {
        setQuestion(res.next_question);
        setQuestionStartedAt(Date.now());
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit answer");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-full flex-1 flex-col bg-slate-50">
      <Navbar />
      <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col gap-6 px-6 py-8">
        <h1 className="text-xl font-bold text-slate-900">Adaptive mock test</h1>

        {error && <p className="text-sm text-red-600">{error}</p>}

        {!testId && !result && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <p className="text-sm text-slate-500">
              Questions are drawn from your weakest topics and (if selected) your target
              company&apos;s highest-frequency topics. Difficulty adapts after every answer.
            </p>
            <div className="mt-4 flex flex-col gap-3">
              <label className="flex flex-col gap-1 text-sm font-medium text-slate-700">
                Target company (optional)
                <select
                  value={targetCompany}
                  onChange={(e) => setTargetCompany(e.target.value)}
                  className="rounded-md border border-slate-300 px-3 py-2 text-sm"
                >
                  <option value="">None</option>
                  {companies.map((c) => (
                    <option key={c.id} value={c.name}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="flex flex-col gap-1 text-sm font-medium text-slate-700">
                Number of questions
                <input
                  type="number"
                  min={3}
                  max={15}
                  value={numQuestions}
                  onChange={(e) => setNumQuestions(Number(e.target.value))}
                  className="rounded-md border border-slate-300 px-3 py-2 text-sm"
                />
              </label>
              <button
                onClick={handleStart}
                disabled={loading}
                className="mt-2 rounded-md bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700 disabled:opacity-50"
              >
                {loading ? "Starting..." : "Start test"}
              </button>
            </div>
          </div>
        )}

        {question && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>
                Question {questionIndex + 1} of {totalQuestions}
              </span>
              <span className={`rounded-full px-2 py-0.5 font-semibold capitalize ${DIFFICULTY_COLOR[question.difficulty]}`}>
                {question.difficulty}
              </span>
            </div>
            <div className="mt-3 h-1.5 w-full rounded-full bg-slate-100">
              <div
                className="h-1.5 rounded-full bg-slate-800"
                style={{ width: `${(questionIndex / totalQuestions) * 100}%` }}
              />
            </div>

            <p className="mt-4 text-xs font-medium uppercase tracking-wide text-slate-400">
              {formatTopicName(question.topic_name)}
            </p>
            <a
              href={`https://leetcode.com/problems/${question.problem_ref}/`}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-1 block text-lg font-semibold text-slate-900 underline decoration-slate-300 hover:decoration-slate-600"
            >
              {question.problem_ref.replace(/-/g, " ")}
            </a>
            <p className="mt-1 text-xs text-slate-400">Opens on LeetCode in a new tab.</p>

            <div className="mt-6 flex gap-3">
              <button
                onClick={() => handleAnswer(true)}
                disabled={loading}
                className="flex-1 rounded-md bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
              >
                Solved it
              </button>
              <button
                onClick={() => handleAnswer(false)}
                disabled={loading}
                className="flex-1 rounded-md bg-rose-600 px-4 py-2 text-sm font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
              >
                Couldn&apos;t solve
              </button>
            </div>
          </div>
        )}

        {result && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
              Test complete
            </h2>
            <p className="mt-2 text-4xl font-bold text-slate-900">{Math.round(result.score)}%</p>
            <p className="text-sm text-slate-400">
              Total time: {Math.round(result.time_taken_sec / 60)} min
            </p>
            {result.weak_topics_after.length > 0 && (
              <div className="mt-4">
                <p className="text-sm font-medium text-slate-700">Topics to revisit:</p>
                <ul className="mt-1 flex flex-wrap gap-2">
                  {result.weak_topics_after.map((t) => (
                    <li key={t} className="rounded-full bg-rose-100 px-2 py-0.5 text-xs text-rose-700">
                      {formatTopicName(t)}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <button
              onClick={() => {
                setTestId(null);
                setResult(null);
              }}
              className="mt-6 rounded-md bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700"
            >
              Take another test
            </button>
          </div>
        )}
      </main>
    </div>
  );
}
