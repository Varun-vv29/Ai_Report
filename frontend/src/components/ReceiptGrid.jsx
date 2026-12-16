import { API_URL } from "../api";
import { setupName, tagLabel } from "../lib";
import { Mark } from "./Marks";
import Section from "./Section";

export default function ReceiptGrid({ receipts, setups, onOpen }) {
  return (
    <Section id="receipts" title="Answer sheets" note="Open a receipt to see both answers and how each was marked">
      <ul className="grid grid-cols-2 gap-x-4 gap-y-6 sm:grid-cols-3 lg:grid-cols-5">
        {receipts.map((r) => (
          <li key={r.id}>
            <button
              onClick={() => onOpen(r.id)}
              className="group block w-full text-left"
              aria-label={`Open receipt ${r.id}, ${r.tags.map(tagLabel).join(", ")}`}
            >
              <span className="block aspect-[4/3] overflow-hidden rounded-[2px] border border-rule bg-white shadow-[0_1px_2px_rgba(26,34,56,0.08)] transition-colors group-hover:border-ink/60">
                <img
                  src={`${API_URL}/receipts/${r.file ?? `${r.id}.png`}`}
                  alt=""
                  loading="lazy"
                  className="h-full w-full object-cover object-top"
                />
              </span>
              <span className="mt-2 flex items-baseline justify-between gap-2">
                <span className="font-semibold">{r.id}</span>
                <span className="truncate text-sm text-ink-soft">{r.tags.map(tagLabel).join(", ")}</span>
              </span>
              <span className="mt-1 flex gap-3 text-sm">
                {setups.map((s) => (
                  <span key={s.id} className="flex items-center gap-1">
                    {setupName(s.id)}
                    <Mark ok={r[`${s.id}_ok`]} className="h-4 w-4" />
                  </span>
                ))}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </Section>
  );
}
