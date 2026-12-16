import { setupName } from "../lib";
import Section from "./Section";

export default function Recommendation({ recommendation, setups }) {
  const { pick, reason } = recommendation;
  return (
    <Section id="remark" title="Remark" note="Which model we would use">
      {pick ? (
        <>
          <p className="type-condensed text-4xl font-bold leading-tight sm:text-5xl">We choose {setupName(pick)}.</p>
          <p className="mt-1 text-sm text-ink-soft">{setups[pick]?.model}</p>
          <p className="mt-4 max-w-[62ch] text-lg leading-relaxed">{reason}</p>
        </>
      ) : (
        <p className="text-lg text-ink-soft">No pick yet. A model is chosen once both have answered.</p>
      )}
    </Section>
  );
}
