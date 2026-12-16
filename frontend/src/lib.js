export const SETUP_COLORS = { flash: "indigo", lite: "amber" };

// Literal class names so Tailwind can see them at build time.
export const ACCENT = {
  indigo: {
    text: "text-indigo-400",
    bar: "bg-indigo-500",
    ring: "ring-indigo-500/60",
    soft: "bg-indigo-500/10",
    dot: "bg-indigo-400",
    border: "border-indigo-500/40",
  },
  amber: {
    text: "text-amber-400",
    bar: "bg-amber-500",
    ring: "ring-amber-500/60",
    soft: "bg-amber-500/10",
    dot: "bg-amber-400",
    border: "border-amber-500/40",
  },
};

export const BAND = {
  green: "bg-emerald-500/15 text-emerald-300",
  amber: "bg-amber-500/15 text-amber-300",
  red: "bg-rose-500/15 text-rose-300",
  zinc: "bg-zinc-800 text-zinc-500",
};

export function accentFor(setupId) {
  return ACCENT[SETUP_COLORS[setupId] ?? "indigo"];
}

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
