import { accentFor, setupName } from "../lib";

export default function Recommendation({ recommendation, setups }) {
  const { pick, reason } = recommendation;
  if (!pick) {
    return (
      <section className="rounded-2xl border border-zinc-800 bg-zinc-900 p-5 text-zinc-400">
        <h2 className="text-sm font-semibold uppercase tracking-wider">Recommendation</h2>
        <p className="mt-2">{reason}</p>
      </section>
    );
  }
  const a = accentFor(pick);
  return (
    <section className={`rounded-2xl border bg-zinc-900 p-5 ring-1 ${a.border} ${a.ring} ${a.soft}`}>
      <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-400">Recommendation</h2>
      <p className="mt-2 text-2xl font-extrabold">
        We choose <span className={a.text}>{setupName(pick)}</span>
        <span className="ml-2 text-sm font-medium text-zinc-500">{setups[pick]?.model}</span>
      </p>
      <p className="mt-2 text-zinc-300">{reason}</p>
    </section>
  );
}
