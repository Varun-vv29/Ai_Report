import { setupName } from "../lib";
import Section from "./Section";

export default function Transparency({ config }) {
  if (!config) return null;
  return (
    <Section id="method" title="How it was marked" note="The same prompt, models and rules used for every receipt">
      <div className="grid gap-10 lg:grid-cols-2">
        <div>
          <h3 className="font-semibold">Models</h3>
          <dl className="mt-3 space-y-3">
            {config.setups.map((s) => (
              <div key={s.id}>
                <dt>
                  {setupName(s.id)}: <span className="font-semibold">{s.model}</span>
                </dt>
                {s.fallbacks?.length > 0 && (
                  <dd className="text-sm text-ink-soft">Backups, in order: {s.fallbacks.join(", ")}</dd>
                )}
              </div>
            ))}
          </dl>

          <h3 className="mt-8 font-semibold">Prompt, the same for both</h3>
          <pre className="mt-3 whitespace-pre-wrap border-l-2 border-rule bg-desk/35 px-4 py-3 font-mono text-[0.9rem] leading-relaxed">
            {config.prompt}
          </pre>
        </div>

        <div>
          <h3 className="font-semibold">Marking rules</h3>
          <ul className="mt-3 list-disc space-y-3 pl-5 leading-relaxed marker:text-ink-soft">
            {config.marking_rules.map((r) => (
              <li key={r} className="max-w-[62ch] pl-1">
                {r}
              </li>
            ))}
          </ul>
          {config.repo_url && (
            <p className="mt-6">
              Code, receipts and answer key:{" "}
              <a className="font-semibold underline decoration-ink/30 underline-offset-4 hover:decoration-ink" href={config.repo_url}>
                {config.repo_url.replace(/^https?:\/\//, "")}
              </a>
            </p>
          )}
        </div>
      </div>
    </Section>
  );
}
