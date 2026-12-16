import { accentFor, setupName } from "../lib";
import Card from "./Card";

function Dot({ id, ok }) {
  const state = ok === null || ok === undefined ? "not run" : ok ? "all 4 correct" : "not all correct";
  const colour = ok === null || ok === undefined ? "bg-zinc-600" : ok ? "bg-emerald-400" : "bg-rose-400";
  return (
    <span className="flex items-center gap-1 text-xs" title={`${setupName(id)}: ${state}`}>
      <span className={`font-semibold ${accentFor(id).text}`}>{setupName(id)[0]}</span>
      <span className={`h-2.5 w-2.5 rounded-full ${colour}`} aria-label={state} />
    </span>
  );
}

export default function ReceiptGrid({ receipts, setups, onOpen }) {
  return (
    <Card title="Receipts — click one to see every answer">
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-5">
        {receipts.map((r) => (
          <button
            key={r.id}
            onClick={() => onOpen(r.id)}
            className="rounded-xl border border-zinc-800 bg-zinc-950 p-3 text-left transition hover:border-zinc-600 hover:bg-zinc-800/60"
          >
            <div className="flex items-center justify-between">
              <span className="font-mono font-semibold">{r.id}</span>
              <span className="flex gap-2">
                {setups.map((s) => (
                  <Dot key={s.id} id={s.id} ok={r[`${s.id}_ok`]} />
                ))}
              </span>
            </div>
            <div className="mt-2 flex flex-wrap gap-1">
              {r.tags.map((t) => (
                <span key={t} className="rounded-md bg-zinc-800 px-1.5 py-0.5 font-mono text-[11px] text-zinc-400">
                  {t}
                </span>
              ))}
            </div>
          </button>
        ))}
      </div>
    </Card>
  );
}
