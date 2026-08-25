import { TopicStat } from "@/lib/types";

const BUCKET_COLOR: Record<string, string> = {
  strong: "bg-emerald-500",
  developing: "bg-amber-500",
  weak: "bg-rose-500",
};

function formatTopicName(name: string): string {
  return name
    .split("_")
    .map((w) => w[0].toUpperCase() + w.slice(1))
    .join(" ");
}

export default function TopicMasteryBars({ topics }: { topics: TopicStat[] }) {
  const sorted = [...topics].sort((a, b) => a.mastery_score - b.mastery_score);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        Topic mastery
      </h2>
      <div className="mt-4 flex gap-4 text-xs text-slate-500">
        <span className="flex items-center gap-1">
          <span className="h-2 w-2 rounded-full bg-emerald-500" /> Strong
        </span>
        <span className="flex items-center gap-1">
          <span className="h-2 w-2 rounded-full bg-amber-500" /> Developing
        </span>
        <span className="flex items-center gap-1">
          <span className="h-2 w-2 rounded-full bg-rose-500" /> Weak
        </span>
      </div>

      <div className="mt-4 flex flex-col gap-2">
        {sorted.map((topic) => (
          <div key={topic.topic_name} className="flex items-center gap-3">
            <span className="w-40 shrink-0 text-xs text-slate-600">
              {formatTopicName(topic.topic_name)}
            </span>
            <div className="h-2 flex-1 rounded-full bg-slate-100">
              <div
                className={`h-2 rounded-full ${BUCKET_COLOR[topic.bucket]}`}
                style={{ width: `${Math.round(topic.mastery_score * 100)}%` }}
              />
            </div>
            <span className="w-10 shrink-0 text-right text-xs text-slate-400">
              {topic.solved_count}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
