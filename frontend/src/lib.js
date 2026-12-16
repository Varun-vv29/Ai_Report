export const FIELDS = ["shop", "date", "tax", "total"];

export const FIELD_LABELS = { shop: "Shop name", date: "Date", tax: "Tax", total: "Total" };

// Plain names for the receipt types, with what each one tests.
export const TAGS = {
  clean: { label: "Clean", help: "Plain amounts and dates, no discount" },
  indian_commas: { label: "Lakh commas", help: "Amounts like ₹1,23,456.00" },
  split_tax: { label: "Split GST", help: "CGST and SGST must be added up" },
  noisy: { label: "Noisy scan", help: "Rotated, blurred and speckled" },
};

export function tagLabel(tag) {
  return TAGS[tag]?.label ?? tag;
}

// Literal class names so Tailwind can see them at build time.
export const MARK_TEXT = {
  green: "text-tick",
  amber: "text-caution",
  red: "text-pen",
  zinc: "text-ink-faint",
};

export function pctColor(p) {
  if (p === null || p === undefined) return "zinc";
  if (p >= 80) return "green";
  if (p >= 50) return "amber";
  return "red";
}

export function fmtPct(p) {
  return p === null || p === undefined ? "—" : `${p}%`;
}

export function fmtMs(ms) {
  return ms === null || ms === undefined ? "—" : `${(ms / 1000).toFixed(1)} s`;
}

export function setupName(id) {
  return id.charAt(0).toUpperCase() + id.slice(1);
}

// "3 answered by gemini-3.8-flash, 1 by gemini-2.5-flash" — backup models only; null if none.
export function fallbackNote(answeredBy, primary) {
  const backups = Object.entries(answeredBy ?? {})
    .filter(([model, n]) => model !== primary && n > 0)
    .sort((a, b) => b[1] - a[1]);
  if (!backups.length) return null;
  return backups.map(([model, n], i) => `${n} ${i === 0 ? "answered " : ""}by ${model}`).join(", ");
}

// Typed answers for POST /try: trimmed, blanks left out (a blank field is shown, not marked).
export function answersPayload(form) {
  const out = {};
  for (const f of FIELDS) {
    const v = (form?.[f] ?? "").trim();
    if (v) out[f] = v;
  }
  return out;
}
