# Spec 04 — React UI (one page)

Setup: `npm create vite@latest frontend -- --template react` + Tailwind.
API base from `import.meta.env.VITE_API_URL` (default `http://localhost:8000`).
Keep it simple: `useState` + `useEffect` + `fetch`. No router, no state library.

## Look
Dark theme (zinc-950 background, zinc-900 cards, rounded-2xl, soft borders).
Two accent colours: **flash = indigo**, **lite = amber**, used everywhere for that setup.
Green ✓ / red ✗ badges. Numbers big and bold. One font (Inter).

## Page sections (top to bottom)
1. **Header**: "AI Report Card" + subtitle "Two AIs. Same exam. Fair marking."
   Buttons: `Run test` (POST /run), `Reset` (POST /reset), `Download CSV`.
2. **Progress**: two progress bars (done/total per setup); poll `/progress` every 2 s while running,
   then reload summary.
3. **Scoreboard**: one card per setup:
   - Big: all-4-correct %
   - Small rows: shop / date / tax / total accuracy (bar per field)
   - Avg time, max time, failures count
4. **By tag**: table, rows = tags, columns = setups, cells = % (green ≥ 80, amber 50–79, red < 50).
5. **Recommendation card**: pick + reason from `/summary`, highlighted in the winner's colour.
6. **Receipts**: grid of 20 small tiles (id, tags, two dots for flash/lite ok). Click → viewer.
7. **Receipt viewer** (modal or side panel):
   - Left: receipt image
   - Right: table, rows = shop/date/tax/total, columns = Correct | Flash | Lite;
     each AI cell shows value + ✓/✗ + the `note` (how it was marked) in small grey text
   - Under it: raw AI response (collapsible `<pre>`), latency, error if failed
8. **Transparency panel** (collapsible, bottom): prompt, models, marking rules from `/config`,
   GitHub repo link.

## Deploy (Vercel)
Root = `frontend`, env var `VITE_API_URL` = Render URL.

## Done when
- Page loads saved results without pressing anything
- Clicking any receipt shows image + all three answer sets with ✓/✗ and notes
- Run button shows live progress
