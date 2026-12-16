import { FIELD_LABELS, FIELDS, fmtMs, fmtPct, MARK_TEXT, pctColor, setupName } from "../lib";
import { Circled } from "./Marks";
import Section from "./Section";

function Row({ label, note, children }) {
  return (
    <tr className="border-t border-rule align-baseline">
      <th scope="row" className="py-3 pr-3 text-left font-normal sm:pr-4">
        {label}
        {note && <span className="block text-sm text-ink-soft">{note}</span>}
      </th>
      {children}
    </tr>
  );
}

function AnsweredBy({ s }) {
  const entries = Object.entries(s.answered_by ?? {}).sort((a, b) => b[1] - a[1]);
  if (!entries.length) return "—";
  return (
    <ul className="space-y-0.5">
      {entries.map(([model, n]) => (
        <li key={model}>
          {n} by {model}
          {model !== s.model && <span className="text-ink-soft"> (backup)</span>}
        </li>
      ))}
    </ul>
  );
}

export default function Scoreboard({ summary, allowRun }) {
  const entries = Object.entries(summary.setups);
  const pick = summary.recommendation?.pick;

  if (entries.every(([, s]) => s.done === 0)) {
    return (
      <Section id="marks" title="Marks">
        <p className="text-2xl font-medium">No receipts have been marked yet.</p>
        <p className="mt-2 text-ink-soft">
          {allowRun ? "Press Run test to send every receipt to both models." : "This demo has no saved run to show."}
        </p>
      </Section>
    );
  }

  const cell = "break-words py-3 pr-3 tabular-nums sm:pr-4";

  return (
    <Section id="marks" title="Marks" note="Out of the receipts each model has answered">
      <div className="-mx-1 overflow-x-auto px-1">
        <table className="w-full table-fixed text-[0.95rem] sm:text-base">
          <thead>
            <tr className="align-top">
              <td className="w-[34%] sm:w-[32%]" />
              {entries.map(([id, s]) => (
                <th key={id} scope="col" className="break-words pb-4 pr-3 text-left font-normal sm:pr-4">
                  <span className={`type-condensed text-3xl font-bold ${id === pick ? "highlighter" : ""}`}>
                    {setupName(id)}
                  </span>
                  <span className="mt-1 block text-sm text-ink-soft">{s.model}</span>
                  {id === pick && <span className="block text-sm font-semibold">Our pick</span>}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr className="border-t-2 border-ink align-middle">
              <th scope="row" className="py-5 pr-3 text-left font-semibold sm:pr-4">
                All four correct
                <span className="block text-sm font-normal text-ink-soft">Shop, date, tax and total all right</span>
              </th>
              {entries.map(([id, s], i) => (
                <td key={id} className="py-5 pr-3 sm:pr-4">
                  {s.all_correct === null ? (
                    <span className="type-display text-6xl text-ink-faint">—</span>
                  ) : (
                    <Circled delay={250 + i * 450}>
                      <span className="type-display text-[2.6rem] tabular-nums sm:text-6xl lg:text-7xl">{fmtPct(s.all_correct)}</span>
                    </Circled>
                  )}
                </td>
              ))}
            </tr>
            {FIELDS.map((f) => (
              <Row key={f} label={FIELD_LABELS[f]}>
                {entries.map(([id, s]) => (
                  <td key={id} className={`${cell} font-semibold ${MARK_TEXT[pctColor(s.accuracy[f])]}`}>
                    {fmtPct(s.accuracy[f])}
                  </td>
                ))}
              </Row>
            ))}
            <Row label="Average time" note="Per receipt, for answers that came back">
              {entries.map(([id, s]) => (
                <td key={id} className={`${cell} font-semibold`}>
                  {fmtMs(s.avg_latency_ms)}
                </td>
              ))}
            </Row>
            <Row label="Slowest answer">
              {entries.map(([id, s]) => (
                <td key={id} className={cell}>
                  {fmtMs(s.max_latency_ms)}
                </td>
              ))}
            </Row>
            <Row label="Failed calls" note="Timeouts, bad JSON, no model available">
              {entries.map(([id, s]) => (
                <td key={id} className={`${cell} ${s.failures.count ? "font-semibold text-pen" : ""}`}>
                  {s.failures.count}
                  {s.failures.count > 0 && (
                    <ul className="mt-1 space-y-0.5 text-sm font-normal text-ink-soft">
                      {s.failures.list.map((f) => (
                        <li key={f.receipt_id}>
                          {f.receipt_id}: {f.error}
                        </li>
                      ))}
                    </ul>
                  )}
                </td>
              ))}
            </Row>
            <Row label="Receipts marked">
              {entries.map(([id, s]) => (
                <td key={id} className={cell}>
                  {s.done} of {s.total}
                </td>
              ))}
            </Row>
            <Row label="Answered by" note="A backup model answers when the main one is unavailable">
              {entries.map(([id, s]) => (
                <td key={id} className={`${cell} text-sm`}>
                  <AnsweredBy s={s} />
                </td>
              ))}
            </Row>
          </tbody>
        </table>
      </div>
    </Section>
  );
}
