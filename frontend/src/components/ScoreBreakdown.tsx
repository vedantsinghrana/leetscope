import { ScoreBreakdown as ScoreBreakdownType } from "@/lib/types";

const SUB_SCORES: { key: keyof ScoreBreakdownType; label: string; weight: string }[] = [
  { key: "volume_score", label: "Volume & difficulty mix", weight: "25%" },
  { key: "breadth_score", label: "Topic breadth", weight: "20%" },
  { key: "contest_score", label: "Contest performance", weight: "20%" },
  { key: "consistency_score", label: "Consistency", weight: "15%" },
  { key: "quality_score", label: "Submission quality", weight: "10%" },
  { key: "alignment_score", label: "Target-company alignment", weight: "10%" },
];

export default function ScoreBreakdown({ score }: { score: ScoreBreakdownType }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex items-baseline justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
          Readiness score
        </h2>
        {score.target_company && (
          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600">
            vs {score.target_company}
          </span>
        )}
      </div>
      <p className="mt-2 text-5xl font-bold text-slate-900">{Math.round(score.composite_score)}</p>
      <p className="text-sm text-slate-400">out of 100</p>

      <div className="mt-6 flex flex-col gap-3">
        {SUB_SCORES.map(({ key, label, weight }) => {
          const value = score[key];
          const pct = typeof value === "number" ? Math.round(value * 100) : null;
          return (
            <div key={key}>
              <div className="flex justify-between text-xs text-slate-500">
                <span>
                  {label} <span className="text-slate-400">({weight})</span>
                </span>
                <span>{pct === null ? "n/a" : `${pct}%`}</span>
              </div>
              <div className="mt-1 h-2 w-full rounded-full bg-slate-100">
                <div
                  className="h-2 rounded-full bg-slate-800"
                  style={{ width: `${pct ?? 0}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
