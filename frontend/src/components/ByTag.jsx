import { accentFor, BAND, fmtPct, pctColor, setupName } from "../lib";
import Card from "./Card";

const TAG_HELP = {
  clean: "Baseline",
  indian_commas: "₹1,23,456.00 style amounts",
  split_tax: "CGST + SGST must be added",
  noisy: "Rotated, blurred receipts",
};

export default function ByTag({ summary }) {
  const ids = Object.keys(summary.setups);
  const tags = Object.keys(summary.setups[ids[0]].by_tag);
  return (
    <Card title="Accuracy by receipt type (all 4 correct)">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-zinc-500">
            <th className="pb-2 font-medium">Type</th>
            {ids.map((id) => (
              <th key={id} className={`pb-2 text-center font-semibold ${accentFor(id).text}`}>
                {setupName(id)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {tags.map((tag) => (
            <tr key={tag} className="border-t border-zinc-800">
              <td className="py-2">
                <div className="font-mono text-zinc-200">{tag}</div>
                <div className="text-xs text-zinc-500">{TAG_HELP[tag]}</div>
              </td>
              {ids.map((id) => {
                const p = summary.setups[id].by_tag[tag];
                return (
                  <td key={id} className="py-2 text-center">
                    <span className={`inline-block min-w-16 rounded-lg px-2 py-1 font-semibold tabular-nums ${BAND[pctColor(p)]}`}>
                      {fmtPct(p)}
                    </span>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}
