import { API_URL } from "../api";

const button =
  "rounded-xl px-4 py-2 text-sm font-semibold transition disabled:cursor-not-allowed disabled:opacity-40";

export default function Header({ running, onRun, onReset }) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">AI Report Card</h1>
        <p className="mt-1 text-zinc-400">Two AIs. Same exam. Fair marking.</p>
      </div>
      <div className="flex flex-wrap gap-2">
        <button className={`${button} bg-white text-zinc-950 hover:bg-zinc-200`} onClick={onRun} disabled={running}>
          {running ? "Running…" : "Run test"}
        </button>
        <button
          className={`${button} border border-zinc-700 text-zinc-200 hover:bg-zinc-800`}
          onClick={onReset}
          disabled={running}
        >
          Reset
        </button>
        <a className={`${button} border border-zinc-700 text-zinc-200 hover:bg-zinc-800`} href={`${API_URL}/export.csv`}>
          Download CSV
        </a>
      </div>
    </header>
  );
}
