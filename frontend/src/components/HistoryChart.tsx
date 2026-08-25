"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ScoreBreakdown } from "@/lib/types";

export default function HistoryChart({ history }: { history: ScoreBreakdown[] }) {
  const data = history.map((h) => ({
    date: new Date(h.computed_at).toLocaleDateString(undefined, { month: "short", day: "numeric" }),
    score: h.composite_score,
  }));

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        Score history
      </h2>
      {data.length < 2 ? (
        <p className="mt-4 text-sm text-slate-400">
          Run another analysis later to start seeing a trend line.
        </p>
      ) : (
        <div className="mt-4 h-56 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="date" stroke="#94a3b8" fontSize={12} />
              <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={12} />
              <Tooltip />
              <Line type="monotone" dataKey="score" stroke="#1e293b" strokeWidth={2} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
