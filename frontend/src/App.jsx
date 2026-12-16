import { useCallback, useEffect, useRef, useState } from "react";
import { API_URL, get, post } from "./api";
import ByTag from "./components/ByTag";
import Header from "./components/Header";
import Progress from "./components/Progress";
import ReceiptGrid from "./components/ReceiptGrid";
import ReceiptViewer from "./components/ReceiptViewer";
import Recommendation from "./components/Recommendation";
import Scoreboard from "./components/Scoreboard";
import Transparency from "./components/Transparency";
import TryReceipt from "./components/TryReceipt";

export default function App() {
  const [summary, setSummary] = useState(null);
  const [receipts, setReceipts] = useState([]);
  const [progress, setProgress] = useState(null);
  const [config, setConfig] = useState(null);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [openId, setOpenId] = useState(null);
  const wasRunning = useRef(false);

  const loadResults = useCallback(async () => {
    const [s, r] = await Promise.all([get("/summary"), get("/receipts-list")]);
    setSummary(s);
    setReceipts(r);
  }, []);

  const loadAll = useCallback(async () => {
    try {
      setError(null);
      const [c, p] = await Promise.all([get("/config"), get("/progress")]);
      setConfig(c);
      setProgress(p);
      wasRunning.current = p.running;
      await loadResults();
    } catch (e) {
      setError(e.message);
    }
  }, [loadResults]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  // Poll every 2 s while a test is running; reload results as answers arrive and when it finishes.
  useEffect(() => {
    if (!progress?.running) return;
    const timer = setInterval(async () => {
      try {
        const p = await get("/progress");
        setProgress(p);
        wasRunning.current = p.running;
        await loadResults();
      } catch (e) {
        setError(e.message);
      }
    }, 2000);
    return () => clearInterval(timer);
  }, [progress?.running, loadResults]);

  const run = async () => {
    try {
      const res = await post("/run");
      setNotice(res.started ? null : `The test didn't start: ${res.reason}.`);
      setProgress(await get("/progress"));
    } catch (e) {
      // The server answered but refused (e.g. no API key): show its reason, not "server down".
      if (e.status) setNotice(`The test didn't start. ${e.detail}`);
      else setError(e.message);
    }
  };

  const reset = async () => {
    if (!window.confirm("Clear every saved answer? The next run starts again from the first receipt.")) return;
    try {
      await post("/reset");
      setNotice(null);
      await loadAll();
    } catch (e) {
      setNotice(e.status === 409 ? "Results can't be cleared while a test is running." : e.message);
    }
  };

  const closeViewer = useCallback(() => setOpenId(null), []);

  const setups = config?.setups ?? [];
  const receiptCount = summary ? Object.values(summary.setups)[0]?.total : undefined;

  return (
    <div className="px-2 py-4 sm:px-6 sm:py-10">
      <main className="relative mx-auto max-w-6xl rounded-[3px] bg-sheet shadow-[0_1px_2px_rgba(26,34,56,0.08),0_18px_40px_-18px_rgba(26,34,56,0.35)]">
        {/* The exercise-book margin rule, between the headings and the content. */}
        <div aria-hidden="true" className="absolute inset-y-0 left-[12.75rem] hidden w-px bg-margin md:block" />

        <Header
          running={!!progress?.running}
          allowRun={!!config?.allow_run}
          receiptCount={receiptCount}
          onRun={run}
          onReset={reset}
        />

        {(error || notice) && (
          <div className="px-5 pb-8 sm:px-8 md:pl-[14rem] md:pr-10" role="alert">
            {error && (
              <div className="flex flex-wrap items-center gap-x-4 gap-y-2 border-l-2 border-pen pl-4 text-pen">
                <p>
                  The results server at <span className="font-semibold">{API_URL}</span> didn't answer ({error}). Check
                  that the backend is running, then try again.
                </p>
                <button onClick={loadAll} className="font-semibold underline underline-offset-4">
                  Try again
                </button>
              </div>
            )}
            {notice && <p className="mt-3 border-l-2 border-caution pl-4 text-caution">{notice}</p>}
          </div>
        )}

        {config && <Progress progress={progress} setups={setups} />}

        {summary && (
          <>
            <Scoreboard summary={summary} allowRun={!!config?.allow_run} />
            <Recommendation recommendation={summary.recommendation} setups={summary.setups} />
            <ByTag summary={summary} />
            <ReceiptGrid receipts={receipts} setups={setups} onOpen={setOpenId} />
          </>
        )}

        {config?.allow_try && <TryReceipt setups={setups} />}

        <Transparency config={config} />
      </main>

      {openId && <ReceiptViewer key={openId} id={openId} setups={setups} onClose={closeViewer} />}
    </div>
  );
}
