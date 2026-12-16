import { accentFor, setupName } from "../lib";

export default function Transparency({ config }) {
  if (!config) return null;
  return (
    <details className="rounded-2xl border border-zinc-800 bg-zinc-900 p-5">
      <summary className="cursor-pointer text-sm font-semibold uppercase tracking-wider text-zinc-400">
        Transparency — prompt, models and marking rules
      </summary>
      <div className="mt-4 grid gap-6 md:grid-cols-2">
        <div>
          <h3 className="mb-2 text-sm font-semibold text-zinc-300">Models</h3>
          <ul className="space-y-1 text-sm">
            {config.setups.map((s) => (
              <li key={s.id}>
                <span className={`font-semibold ${accentFor(s.id).text}`}>{setupName(s.id)}</span>
                <span className="ml-2 font-mono text-zinc-400">{s.model}</span>
                {s.fallbacks?.length > 0 && (
                  <div className="ml-4 text-xs text-zinc-500">
                    backups if unavailable: <span className="font-mono">{s.fallbacks.join(" → ")}</span>
                  </div>
                )}
              </li>
            ))}
          </ul>
          <h3 className="mb-2 mt-5 text-sm font-semibold text-zinc-300">Prompt (same for both)</h3>
          <pre className="whitespace-pre-wrap rounded-xl bg-zinc-950 p-3 text-xs text-zinc-300">{config.prompt}</pre>
        </div>
        <div>
          <h3 className="mb-2 text-sm font-semibold text-zinc-300">Marking rules</h3>
          <ul className="list-disc space-y-2 pl-5 text-sm text-zinc-300">
            {config.marking_rules.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
          {config.repo_url && (
            <p className="mt-5 text-sm">
              Code, receipts and answer key:{" "}
              <a className="text-indigo-300 underline" href={config.repo_url}>
                {config.repo_url}
              </a>
            </p>
          )}
        </div>
      </div>
    </details>
  );
}
