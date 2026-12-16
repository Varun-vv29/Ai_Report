import { useEffect, useRef, useState } from "react";
import { API_URL, get } from "../api";
import { FIELD_LABELS, FIELDS, fmtMs, setupName, tagLabel } from "../lib";
import { Mark } from "./Marks";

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

// Mounted with key={id}, so each receipt starts from a clean state.
export default function ReceiptViewer({ id, setups, onClose }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const closeRef = useRef(null);

  useEffect(() => {
    get(`/receipt/${id}`).then(setData, (e) => setError(e.message));
  }, [id]);

  useEffect(() => {
    const opener = document.activeElement;
    closeRef.current?.focus();
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      opener?.focus?.();
    };
  }, [onClose]);

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-ink/55 p-3 sm:p-8"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="viewer-title"
        className="dialog-in w-full max-w-6xl rounded-[3px] bg-sheet shadow-[0_24px_60px_-20px_rgba(10,14,30,0.6)]"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-baseline justify-between gap-4 border-b border-rule px-5 py-4 sm:px-8">
          <h2 id="viewer-title" className="text-2xl font-bold">
            Receipt {id}
            {data && <span className="ml-3 text-base font-normal text-ink-soft">{data.tags.map(tagLabel).join(", ")}</span>}
          </h2>
          <button
            ref={closeRef}
            onClick={onClose}
            className="rounded-[3px] px-3 py-1 text-sm font-semibold hover:bg-desk/60"
          >
            Close
          </button>
        </div>

        <div className="px-5 py-6 sm:px-8">
          {error && <p className="text-pen">This receipt didn't load: {error}</p>}
          {!data && !error && <p className="text-ink-soft">Loading receipt…</p>}

          {data && (
            <div className="grid gap-8 lg:grid-cols-[minmax(0,340px)_1fr]">
              <img
                src={`${API_URL}${data.image_url}`}
                alt={`Receipt ${id}, as both models saw it`}
                className="w-full self-start border border-rule bg-white"
              />

              <div className="min-w-0">
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[30rem]">
                    <thead>
                      <tr className="text-left align-bottom">
                        <td className="w-[18%]" />
                        <th scope="col" className="pb-3 pr-4 font-semibold">Answer key</th>
                        {setups.map((s) => (
                          <th key={s.id} scope="col" className="pb-3 pr-4 font-semibold">
                            {setupName(s.id)}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {FIELDS.map((f) => (
                        <tr key={f} className="border-t border-rule align-top">
                          <th scope="row" className="py-3 pr-4 text-left font-normal text-ink-soft">
                            {FIELD_LABELS[f]}
                          </th>
                          <td className="py-3 pr-4 font-mono font-bold">{String(data.truth[f])}</td>
                          {setups.map((s) => {
                            const ans = data.setups[s.id];
                            const mark = ans.marks?.[f];
                            if (!mark) {
                              return (
                                <td key={s.id} className="py-3 pr-4 text-ink-soft">
                                  Not marked yet
                                </td>
                              );
                            }
                            return (
                              <td key={s.id} className="py-3 pr-4">
                                <div className="flex items-start gap-2">
                                  <Mark ok={mark.correct} className="mt-0.5 h-5 w-5" />
                                  <span className="break-words font-mono">
                                    {ans.status === "failed" ? "no answer" : rawValue(ans, f)}
                                  </span>
                                </div>
                                <div className="mt-1 break-words pl-7 text-xs leading-snug text-ink-soft">{mark.note}</div>
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <h3 className="mt-8 font-semibold">Raw answers</h3>
                <div className="mt-2 divide-y divide-rule border-y border-rule">
                  {setups.map((s) => {
                    const ans = data.setups[s.id];
                    return (
                      <details key={s.id} className="group py-3">
                        <summary className="cursor-pointer">
                          <span className="font-semibold">{setupName(s.id)}</span>
                          <span className="ml-2 text-sm text-ink-soft">
                            {fmtMs(ans.latency_ms)}
                            {ans.model_used && ans.model_used !== s.model && <>, answered by backup {ans.model_used}</>}
                          </span>
                          {ans.status === "failed" && <span className="ml-2 text-sm text-pen">failed: {ans.error}</span>}
                        </summary>
                        <pre className="mt-3 overflow-x-auto whitespace-pre-wrap bg-desk/35 px-4 py-3 font-mono text-sm">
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
    </div>
  );
}
