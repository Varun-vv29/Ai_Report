import { accentFor, fallbackNote, fmtMs, fmtPct, setupName } from "../lib";

const FIELDS = ["shop", "date", "tax", "total"];

function SetupCard({ id, s }) {
  const a = accentFor(id);
  return (
    <section className={`rounded-2xl border bg-zinc-900 p-5 ${a.border}`}>
      <div className="flex items-baseline justify-between">
        <h3 className={`text-lg font-bold ${a.text}`}>{setupName(id)}</h3>
        <span className="text-xs text-zinc-500">{s.model}</span>
      </div>
      <div className="mt-3 flex items-baseline gap-2">
        <span className="text-5xl font-extrabold tabular-nums">{fmtPct(s.all_correct)}</span>
        <span className="text-sm text-zinc-400">all 4 correct</span>
      </div>
      <p className="mt-1 text-xs text-zinc-500">
        {s.done}/{s.total} receipts marked
        {fallbackNote(s.answered_by, s.model) && (
          <span className="text-zinc-400"> · {fallbackNote(s.answered_by, s.model)} (backup)</span>
        )}
      </p>
      <div className="mt-5 space-y-2">
        {FIELDS.map((f) => (
          <div key={f} className="grid grid-cols-[3.5rem_1fr_3.5rem] items-center gap-3 text-sm">
            <span className="capitalize text-zinc-400">{f}</span>
            <div className="h-2 overflow-hidden rounded-full bg-zinc-800">
              <div className={`h-full rounded-full ${a.bar}`} style={{ width: `${s.accuracy[f] ?? 0}%` }} />
            </div>
            <span className="text-right font-semibold tabular-nums">{fmtPct(s.accuracy[f])}</span>
          </div>
        ))}
      </div>
      <dl className="mt-5 grid grid-cols-3 gap-3 border-t border-zinc-800 pt-4 text-center">
        <div>
          <dt className="text-xs text-zinc-500">Avg time</dt>
          <dd className="text-lg font-bold tabular-nums">{fmtMs(s.avg_latency_ms)}</dd>
        </div>
        <div>
          <dt className="text-xs text-zinc-500">Max time</dt>
          <dd className="text-lg font-bold tabular-nums">{fmtMs(s.max_latency_ms)}</dd>
        </div>
        <div>
          <dt className="text-xs text-zinc-500">Failures</dt>
          <dd className={`text-lg font-bold tabular-nums ${s.failures.count ? "text-rose-300" : ""}`}>
            {s.failures.count}
          </dd>
        </div>
      </dl>
      {s.failures.count > 0 && (
        <ul className="mt-3 space-y-1 text-xs text-zinc-400">
          {s.failures.list.map((f) => (
            <li key={f.receipt_id}>
              <span className="font-mono">{f.receipt_id}</span>: {f.error}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default function Scoreboard({ summary }) {
  const entries = Object.entries(summary.setups);
  if (entries.every(([, s]) => s.done === 0)) {
    return (
      <section className="rounded-2xl border border-dashed border-zinc-700 bg-zinc-900/50 p-10 text-center text-zinc-400">
        No results yet — press <span className="font-semibold text-zinc-200">Run test</span>.
      </section>
    );
  }
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {entries.map(([id, s]) => (
        <SetupCard key={id} id={id} s={s} />
      ))}
    </div>
  );
}
