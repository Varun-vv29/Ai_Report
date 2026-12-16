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
      setNotice(res.started ? null : `Not started: ${res.reason}`);
      setProgress(await get("/progress"));
    } catch (e) {
      setError(e.message);
    }
  };

  const reset = async () => {
    if (!window.confirm("Delete all saved answers and start fresh?")) return;
    try {
      await post("/reset");
      setNotice(null);
      await loadAll();
    } catch (e) {
      setNotice(e.status === 409 ? "Can't reset while a test is running." : e.message);
    }
  };

  const setups = config?.setups ?? [];

  return (
    <main className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <Header running={!!progress?.running} onRun={run} onReset={reset} />

      {error && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-rose-500/40 bg-rose-500/10 p-4 text-rose-200">
          <span>
            Can't reach the API at <span className="font-mono">{API_URL}</span> ({error})
          </span>
          <button onClick={loadAll} className="rounded-lg bg-rose-500/20 px-3 py-1 font-semibold hover:bg-rose-500/30">
            Retry
          </button>
        </div>
      )}
      {notice && <div className="rounded-2xl border border-amber-500/40 bg-amber-500/10 p-4 text-amber-200">{notice}</div>}

      {config && <Progress progress={progress} setups={setups} />}

      {summary && (
        <>
          <Scoreboard summary={summary} />
          <div className="grid gap-6 lg:grid-cols-2">
            <ByTag summary={summary} />
            <Recommendation recommendation={summary.recommendation} setups={summary.setups} />
          </div>
          <ReceiptGrid receipts={receipts} setups={setups} onOpen={setOpenId} />
        </>
      )}

      <Transparency config={config} />

      {openId && <ReceiptViewer id={openId} setups={setups} onClose={() => setOpenId(null)} />}
    </main>
  );
}
