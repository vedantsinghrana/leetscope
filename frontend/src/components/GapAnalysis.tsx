import { GapItem } from "@/lib/types";

function formatTopicName(name: string): string {
  return name
    .split("_")
    .map((w) => w[0].toUpperCase() + w.slice(1))
    .join(" ");
}

export default function GapAnalysis({
  company,
  gaps,
}: {
  company: string;
  gaps: GapItem[];
}) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        Gap analysis vs {company}
      </h2>
      {gaps.length === 0 ? (
        <p className="mt-4 text-sm text-slate-400">
          No urgent gaps found for this company based on your current profile.
        </p>
      ) : (
        <ol className="mt-4 flex flex-col gap-3">
          {gaps.map((gap, i) => (
            <li key={gap.topic} className="flex items-center gap-3">
              <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-slate-900 text-xs font-semibold text-white">
                {i + 1}
              </span>
              <div className="flex-1">
                <div className="flex justify-between text-sm">
                  <span className="font-medium text-slate-800">{formatTopicName(gap.topic)}</span>
                  <span className="text-xs capitalize text-slate-400">{gap.bucket}</span>
                </div>
                <div className="mt-1 h-1.5 w-full rounded-full bg-slate-100">
                  <div
                    className="h-1.5 rounded-full bg-rose-500"
                    style={{ width: `${Math.round(gap.gap_score * 100)}%` }}
                  />
                </div>
              </div>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
