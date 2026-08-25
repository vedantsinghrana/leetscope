"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError, getReviewQueue, submitReview } from "@/lib/api";
import { getStoredUserId } from "@/lib/session";
import { ReviewItem } from "@/lib/types";
import Navbar from "@/components/Navbar";

function formatTopicName(name: string): string {
  return name
    .split("_")
    .map((w) => w[0].toUpperCase() + w.slice(1))
    .join(" ");
}

export default function ReviewPage() {
  const router = useRouter();
  const [userId, setUserId] = useState<number | null>(null);
  const [queue, setQueue] = useState<ReviewItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const refreshQueue = useCallback(async (uid: number) => {
    setLoading(true);
    setError(null);
    try {
      const items = await getReviewQueue(uid);
      setQueue(items);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load review queue");
    } finally {
      setLoading(false);
    }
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
    refreshQueue(uid);
  }, [router, refreshQueue]);

  async function handleReview(itemId: number, correct: boolean) {
    setLoading(true);
    setError(null);
    try {
      await submitReview(itemId, correct);
      setQueue((prev) => (prev ? prev.filter((item) => item.id !== itemId) : prev));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit review");
    } finally {
      setLoading(false);
    }
  }

  if (!userId) return null;

  return (
    <div className="flex min-h-full flex-1 flex-col bg-slate-50">
      <Navbar />
      <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col gap-6 px-6 py-8">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Review queue</h1>
          <p className="mt-1 text-sm text-slate-500">
            Problems you missed on a mock test, resurfacing on a spaced schedule until mastered.
          </p>
        </div>

        {error && <p className="text-sm text-red-600">{error}</p>}

        {queue === null || (loading && queue.length === 0) ? (
          <p className="text-sm text-slate-400">Loading...</p>
        ) : queue.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
            Nothing due for review right now. Missed problems from mock tests will show up here on
            a spaced schedule.
          </div>
        ) : (
          <ul className="flex flex-col gap-3">
            {queue.map((item) => (
              <li
                key={item.id}
                className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
              >
                <div>
                  <a
                    href={`https://leetcode.com/problems/${item.problem_ref}/`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-medium text-slate-900 underline decoration-slate-300 hover:decoration-slate-600"
                  >
                    {item.problem_ref.replace(/-/g, " ")}
                  </a>
                  <p className="text-xs text-slate-400">
                    {formatTopicName(item.topic_name)} &middot; box {item.box}
                  </p>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => handleReview(item.id, true)}
                    disabled={loading}
                    className="rounded-md bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                  >
                    Solved it
                  </button>
                  <button
                    onClick={() => handleReview(item.id, false)}
                    disabled={loading}
                    className="rounded-md bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
                  >
                    Still stuck
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </main>
    </div>
  );
}
