import { useEffect, useRef, useState } from "react";
import { postJson } from "../api";
import { FIELD_LABELS, FIELDS, answersPayload, fmtMs, setupName } from "../lib";
import { Mark } from "./Marks";
import Section from "./Section";

const EMPTY = { shop: "", date: "", tax: "", total: "" };
const PLACEHOLDERS = { shop: "e.g. FreshMart", date: "e.g. 05/12/2026", tax: "e.g. 82.88", total: "e.g. 1,740.38" };

function readAsDataURL(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

function shown(value) {
  return value === null || value === undefined || value === "" ? "null" : String(value);
}

// Upload a receipt; each model reads it (one request per model, so each column fills as soon as
// its model answers). Typed answers are marked by the exam's marker. Nothing is saved.
export default function TryReceipt({ setups }) {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [form, setForm] = useState(EMPTY);
  const [results, setResults] = useState({}); // setup id -> "reading" | result | { failedRequest }
  const [typed, setTyped] = useState({});
  const [error, setError] = useState(null);
  const [dragging, setDragging] = useState(false);
  const requestId = useRef(0);

  useEffect(() => {
    if (!file) return undefined;
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const choose = (f) => {
    if (!f) return;
    requestId.current += 1; // answers still on their way belong to the old image
    setFile(f);
    setResults({});
    setError(f.type.startsWith("image/") ? null : "That file isn't an image. Choose a PNG or JPG photo of a receipt.");
  };

  const reading = Object.values(results).some((r) => r === "reading");

  const read = async (e) => {
    e.preventDefault();
    if (!file) return;
    const id = ++requestId.current;
    const answers = answersPayload(form);
    setError(null);
    setTyped(answers);
    setResults(Object.fromEntries(setups.map((s) => [s.id, "reading"])));
    let image;
    try {
      image = await readAsDataURL(file);
    } catch {
      setError("This file couldn't be read. Try choosing it again.");
      setResults({});
      return;
    }
    setups.forEach(async (s) => {
      let result;
      try {
        result = await postJson(`/try/${s.id}`, { image, answers });
      } catch (err) {
        if (requestId.current !== id) return;
        if (err.status === 400) {
          setError(err.detail === "not an image" ? "That file isn't an image the models can read." : `${err.detail}.`);
          setResults({});
          return;
        }
        result = { failedRequest: err.message };
      }
      if (requestId.current !== id) return;
      setResults((prev) => ({ ...prev, [s.id]: result }));
    });
  };

  const hasResults = Object.keys(results).length > 0;
  const anyTyped = Object.keys(typed).length > 0;

  return (
    <Section id="try" title="Try your own" note="Upload a receipt. Nothing is saved; the scores above don't change.">
      <form onSubmit={read} className="grid gap-6 lg:grid-cols-[minmax(0,280px)_1fr]">
        <label
          className={`flex min-h-48 cursor-pointer flex-col items-center justify-center gap-2 border-2 border-dashed px-4 py-6 text-center transition-colors ${
            dragging ? "border-ink bg-desk/50" : "border-rule hover:border-ink/40"
          }`}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            choose(e.dataTransfer.files?.[0]);
          }}
        >
          {preview && file?.type.startsWith("image/") ? (
            <img src={preview} alt="The receipt you chose" className="max-h-72 w-auto border border-rule bg-white" />
          ) : (
            <span className="text-ink-soft">
              Drop a receipt photo here,
              <br />
              or <span className="font-semibold text-ink underline underline-offset-4">choose a file</span>
            </span>
          )}
          {file && <span className="break-all text-xs text-ink-soft">{file.name}</span>}
          <input
            type="file"
            accept="image/*"
            className="sr-only"
            onChange={(e) => {
              choose(e.target.files?.[0]);
              e.target.value = "";
            }}
          />
        </label>

        <div>
          <p className="font-semibold">The right answers (optional)</p>
          <p className="mt-1 text-sm text-ink-soft">
            Fill in what the receipt says and each model gets a tick or a cross. Leave a box empty to just see what the
            models read.
          </p>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            {FIELDS.map((f) => (
              <label key={f} className="block">
                <span className="text-sm text-ink-soft">{FIELD_LABELS[f]}</span>
                <input
                  value={form[f]}
                  onChange={(e) => setForm((prev) => ({ ...prev, [f]: e.target.value }))}
                  placeholder={PLACEHOLDERS[f]}
                  className="mt-1 block w-full rounded-[3px] border border-rule bg-white px-3 py-2 font-mono placeholder:font-sans placeholder:text-ink-faint focus:border-ink"
                />
              </label>
            ))}
          </div>
          <div className="mt-5 flex flex-wrap items-center gap-4">
            <button
              type="submit"
              disabled={!file || reading || !file.type.startsWith("image/")}
              className="inline-flex items-center rounded-[3px] bg-ink px-4 py-2 text-sm font-semibold text-sheet transition-colors hover:bg-ink/85 disabled:cursor-not-allowed disabled:opacity-40"
            >
              {reading ? "Reading…" : "Read it"}
            </button>
            {!file && <span className="text-sm text-ink-soft">Choose a receipt first.</span>}
          </div>
          {error && (
            <p className="mt-4 border-l-2 border-pen pl-4 text-pen" role="alert">
              {error}
            </p>
          )}
        </div>
      </form>

      {hasResults && (
        <div className="mt-8 overflow-x-auto" aria-live="polite">
          <table className="w-full min-w-[34rem]">
            <thead>
              <tr className="text-left align-bottom">
                <td className="w-[16%]" />
                {anyTyped && <th scope="col" className="pb-3 pr-4 font-semibold">Your answer</th>}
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
                  {anyTyped && <td className="py-3 pr-4 font-mono font-bold">{typed[f] ?? "–"}</td>}
                  {setups.map((s) => {
                    const r = results[s.id];
                    if (r === "reading" || r === undefined) {
                      return (
                        <td key={s.id} className="py-3 pr-4 text-ink-soft">
                          Reading…
                        </td>
                      );
                    }
                    if (r.failedRequest || r.status === "failed") {
                      return (
                        <td key={s.id} className="py-3 pr-4">
                          <div className="flex items-start gap-2">
                            {r.marks?.[f] && <Mark ok={false} className="mt-0.5 h-5 w-5" />}
                            <span className="text-pen">no answer</span>
                          </div>
                        </td>
                      );
                    }
                    const mark = r.marks?.[f];
                    return (
                      <td key={s.id} className="py-3 pr-4">
                        <div className="flex items-start gap-2">
                          {mark && <Mark ok={mark.correct} className="mt-0.5 h-5 w-5" />}
                          <span className="break-words font-mono">{shown(r.values?.[f])}</span>
                        </div>
                        {mark && <div className="mt-1 break-words pl-7 text-xs leading-snug text-ink-soft">{mark.note}</div>}
                      </td>
                    );
                  })}
                </tr>
              ))}
              <tr className="border-t border-rule align-top">
                <th scope="row" className="py-3 pr-4 text-left font-normal text-ink-soft">
                  Time
                </th>
                {anyTyped && <td />}
                {setups.map((s) => {
                  const r = results[s.id];
                  if (r === "reading" || r === undefined) return <td key={s.id} />;
                  if (r.failedRequest) {
                    return (
                      <td key={s.id} className="py-3 pr-4 text-sm text-pen">
                        The request failed: {r.failedRequest}
                      </td>
                    );
                  }
                  return (
                    <td key={s.id} className="py-3 pr-4 text-sm">
                      {r.status === "failed" ? (
                        <span className="text-pen">failed: {r.error}</span>
                      ) : (
                        <span className="font-semibold">{fmtMs(r.latency_ms)}</span>
                      )}
                      <div className="text-xs text-ink-soft">
                        {r.model_used && r.model_used !== r.model ? `answered by backup ${r.model_used}` : r.model}
                      </div>
                    </td>
                  );
                })}
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </Section>
  );
}
