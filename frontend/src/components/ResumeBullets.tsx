export default function ResumeBullets({ bullets }: { bullets: string[] }) {
  if (bullets.length === 0) return null;

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        Resume bullets
      </h2>
      <p className="mt-1 text-xs text-slate-400">Generated from your current stats.</p>
      <ul className="mt-4 flex flex-col gap-3">
        {bullets.map((bullet, i) => (
          <li key={i} className="rounded-md bg-slate-50 p-3 text-sm text-slate-700">
            {bullet}
          </li>
        ))}
      </ul>
    </div>
  );
}
