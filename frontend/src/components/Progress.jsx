import { setupName } from "../lib";
import Section from "./Section";

// Shown only while a test runs, or when a run stopped before every receipt was answered.
export default function Progress({ progress, setups }) {
  if (!progress) return null;
  const counts = setups.map((s) => ({ id: s.id, ...(progress[s.id] ?? { done: 0, total: 0 }) }));
  const started = counts.some((c) => c.done > 0);
  const unfinished = counts.some((c) => c.done < c.total);
  if (!progress.running && !(started && unfinished) && !progress.last_error) return null;

  return (
    <Section
      id="progress"
      title={progress.running ? "Marking now" : "Unfinished run"}
      note={progress.running ? "Results below update as answers arrive" : "Run the test again to carry on"}
    >
      <div className="grid max-w-2xl gap-5 sm:grid-cols-2" role="status">
        {counts.map((c) => (
          <div key={c.id}>
            <div className="mb-1.5 flex justify-between">
              <span className="font-semibold">{setupName(c.id)}</span>
              <span className="tabular-nums text-ink-soft">
                {c.done} of {c.total}
              </span>
            </div>
            <div className="h-1.5 bg-rule">
              <div
                className="h-full bg-ink transition-[width] duration-500"
                style={{ width: `${c.total ? (100 * c.done) / c.total : 0}%` }}
              />
            </div>
          </div>
        ))}
      </div>
      {progress.last_error && (
        <p className="mt-4 border-l-2 border-pen pl-3 text-pen">The last run stopped: {progress.last_error}</p>
      )}
    </Section>
  );
}
