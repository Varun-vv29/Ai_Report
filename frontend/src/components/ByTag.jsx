import { fmtPct, MARK_TEXT, pctColor, setupName, TAGS } from "../lib";
import Section from "./Section";

export default function ByTag({ summary }) {
  const ids = Object.keys(summary.setups);
  const tags = Object.keys(summary.setups[ids[0]].by_tag);
  return (
    <Section id="by-type" title="By receipt type" note="Share of receipts with all four correct">
      <div className="-mx-1 overflow-x-auto px-1">
        <table className="w-full table-fixed text-[0.95rem] sm:text-base">
          <thead>
            <tr className="text-left">
              <td className="w-[34%] sm:w-[32%]" />
              {ids.map((id) => (
                <th key={id} scope="col" className="pb-3 pr-4 font-semibold">
                  {setupName(id)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {tags.map((tag) => (
              <tr key={tag} className="border-t border-rule align-baseline">
                <th scope="row" className="py-3 pr-4 text-left font-normal">
                  {TAGS[tag]?.label ?? tag}
                  {TAGS[tag] && <span className="block text-sm text-ink-soft">{TAGS[tag].help}</span>}
                </th>
                {ids.map((id) => {
                  const p = summary.setups[id].by_tag[tag];
                  return (
                    <td key={id} className={`py-3 pr-4 font-semibold tabular-nums ${MARK_TEXT[pctColor(p)]}`}>
                      {fmtPct(p)}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Section>
  );
}
