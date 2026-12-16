import { API_URL } from "../api";
import Section from "./Section";

const button =
  "inline-flex items-center rounded-[3px] px-4 py-2 text-sm font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-40";

export default function Header({ running, allowRun, receiptCount, onRun, onReset }) {
  return (
    <Section id="top">
      <header>
        <h1 className="type-display text-[clamp(3.25rem,9vw,6.5rem)] leading-[0.88]">AI Report Card</h1>
        <p className="mt-4 text-2xl font-medium leading-tight sm:text-[1.75rem]">
          Two AIs. Same exam. Fair marking.
        </p>
        <p className="mt-3 max-w-[60ch] text-base leading-relaxed text-ink-soft">
          Two Gemini models read the same {receiptCount ?? 20} made-up shop receipts. Each answer is marked on four
          things: the shop name, the date, the tax and the total.
        </p>

        <div className="mt-7 flex flex-wrap items-center gap-x-5 gap-y-3">
          {allowRun ? (
            <>
              <button className={`${button} bg-ink text-sheet hover:bg-ink/85`} onClick={onRun} disabled={running}>
                {running ? "Marking…" : "Run test"}
              </button>
              <button
                className={`${button} border border-ink/30 hover:border-ink hover:bg-desk/50`}
                onClick={onReset}
                disabled={running}
              >
                Clear results
              </button>
            </>
          ) : (
            <p className="text-sm text-ink-soft">This demo is read-only and shows the saved run.</p>
          )}
          <a
            className="text-sm font-semibold underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
            href={`${API_URL}/export.csv`}
          >
            Download every answer (CSV)
          </a>
        </div>
      </header>
    </Section>
  );
}
