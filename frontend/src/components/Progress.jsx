import { accentFor, setupName } from "../lib";
import Card from "./Card";

export default function Progress({ progress, setups }) {
  if (!progress) return null;
  return (
    <Card title={progress.running ? "Test running" : "Progress"}>
      <div className="grid gap-4 sm:grid-cols-2">
        {setups.map((s) => {
          const p = progress[s.id] ?? { done: 0, total: 0 };
          const pct = p.total ? (100 * p.done) / p.total : 0;
          const a = accentFor(s.id);
          return (
            <div key={s.id}>
              <div className="mb-1 flex justify-between text-sm">
                <span className={`font-semibold ${a.text}`}>{setupName(s.id)}</span>
                <span className="tabular-nums text-zinc-400">
                  {p.done}/{p.total}
                </span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-zinc-800">
                <div className={`h-full rounded-full ${a.bar} transition-all`} style={{ width: `${pct}%` }} />
              </div>
            </div>
          );
        })}
      </div>
      {progress.last_error && <p className="mt-3 text-sm text-rose-300">Last run stopped: {progress.last_error}</p>}
    </Card>
  );
}
