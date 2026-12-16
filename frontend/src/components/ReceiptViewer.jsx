import { useEffect, useState } from "react";
import { API_URL, get } from "../api";
import { accentFor, fmtMs, setupName } from "../lib";

const FIELDS = ["shop", "date", "tax", "total"];

function Badge({ ok }) {
  return ok ? (
    <span className="rounded-md bg-emerald-500/15 px-1.5 text-xs font-bold text-emerald-300">✓</span>
  ) : (
    <span className="rounded-md bg-rose-500/15 px-1.5 text-xs font-bold text-rose-300">✗</span>
  );
}

function rawValue(answer, field) {
  try {
    const parsed = JSON.parse(answer.raw_response);
    const obj = Array.isArray(parsed) ? parsed[0] : parsed;
    const v = obj?.[field];
    return v === null || v === undefined ? "null" : String(v);
  } catch {
    return "—";
  }
}

export default function ReceiptViewer({ id, setups, onClose }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    setData(null);
    setError(null);
    get(`/receipt/${id}`).then(setData, (e) => setError(e.message));
  }, [id]);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-black/70 p-4 sm:p-8" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-label={`Receipt ${id}`}
        className="w-full max-w-6xl rounded-2xl border border-zinc-800 bg-zinc-900 p-5"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-xl font-bold">
            Receipt <span className="font-mono">{id}</span>
            {data && <span className="ml-3 font-mono text-sm text-zinc-500">{data.tags.join(", ")}</span>}
          </h2>
          <button onClick={onClose} className="rounded-lg px-3 py-1 text-zinc-400 hover:bg-zinc-800 hover:text-white">
            Close ✕
          </button>
        </div>

        {error && <p className="text-rose-300">Could not load receipt: {error}</p>}
        {!data && !error && <p className="text-zinc-500">Loading…</p>}

        {data && (
          <div className="grid gap-6 lg:grid-cols-[minmax(0,360px)_1fr]">
            <img src={`${API_URL}${data.image_url}`} alt={`Receipt ${id}`} className="w-full rounded-xl bg-white" />

            <div className="min-w-0">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-zinc-500">
                      <th className="pb-2 pr-3 font-medium">Field</th>
                      <th className="pb-2 pr-3 font-medium">Correct</th>
                      {setups.map((s) => (
                        <th key={s.id} className={`pb-2 pr-3 font-semibold ${accentFor(s.id).text}`}>
                          {setupName(s.id)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {FIELDS.map((f) => (
                      <tr key={f} className="border-t border-zinc-800 align-top">
                        <td className="py-2 pr-3 capitalize text-zinc-400">{f}</td>
                        <td className="py-2 pr-3 font-semibold">{String(data.truth[f])}</td>
                        {setups.map((s) => {
                          const ans = data.setups[s.id];
                          const mark = ans.marks?.[f];
                          if (!mark) return <td key={s.id} className="py-2 pr-3 text-zinc-600">not run</td>;
                          return (
                            <td key={s.id} className="py-2 pr-3">
                              <div className="flex items-start gap-2">
                                <Badge ok={mark.correct} />
                                <span className="break-words">{ans.status === "failed" ? "—" : rawValue(ans, f)}</span>
                              </div>
                              <div className="mt-1 break-words text-xs text-zinc-500">{mark.note}</div>
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="mt-5 space-y-3">
                {setups.map((s) => {
                  const ans = data.setups[s.id];
                  return (
                    <details key={s.id} className="rounded-xl border border-zinc-800 bg-zinc-950 p-3">
                      <summary className="cursor-pointer text-sm">
                        <span className={`font-semibold ${accentFor(s.id).text}`}>{setupName(s.id)}</span>
                        <span className="ml-2 text-zinc-500">
                          raw answer · {fmtMs(ans.latency_ms)}
                          {ans.model_used && ans.model_used !== s.model && (
                            <span className="ml-2 text-zinc-300">answered by backup {ans.model_used}</span>
                          )}
                          {ans.status === "failed" && <span className="ml-2 text-rose-300">failed: {ans.error}</span>}
                        </span>
                      </summary>
                      <pre className="mt-2 overflow-x-auto whitespace-pre-wrap text-xs text-zinc-300">
                        {ans.raw_response ?? (ans.status ? "(no response)" : "(not run yet)")}
                      </pre>
                    </details>
                  );
                })}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
