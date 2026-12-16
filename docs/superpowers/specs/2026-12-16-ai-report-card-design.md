# AI Report Card — Design (2026-12-16)

## Intent
Two Gemini setups (Flash and Flash-Lite) sit the same "exam" of 20 made-up Indian shop
receipts. A fair marker grades shop / date / tax / total against known answers, a one-page
web app shows scores, speed, failures, accuracy by receipt type and every receipt, and a
recommendation says which model to choose. Timed submission (~2 hours budget), so the demo
must be reproducible and trustworthy.

## Source of truth
The full design is the spec set in `C:\Users\Varun\OneDrive\Desktop\ai-report-card-specs\`:
`PLAN.md`, `01_RECEIPTS.md`, `02_RUNNER_MARKING.md`, `03_API.md`, `04_FRONTEND.md`, `README.md`.
Build them in order 01 → 02 → 03 → 04. **This document records only the decisions and
corrections made on top of those specs; where it disagrees with a spec, this document wins.**

## Goals / non-goals / anti-goals
- Goals: everything in the specs' "Done when" sections; reproducible receipts (seed 42);
  marking that a reviewer can check by hand.
- Non-goals: realism beyond what the specs ask (e.g. GST computed on post-discount value),
  more than 20 receipts, parallel calls.
- Anti-goals: an answer key that disagrees with the printed receipt; a correct AI answer
  marked wrong because of how the marker parses it; a by-tag table that cannot say which
  difficulty caused a failure.

## Approaches (for the tag layout — the one open design question)
| Option | Trade-off | Decision |
|---|---|---|
| A. One tag per receipt, 5 each | Each by-tag row isolates one difficulty; each row is out of 5 (one miss = 20 points) | **Chosen** — keeps the demo's headline table interpretable |
| B. Some receipts carry 2 tags | More realistic, but a failure on noisy+split_tax can't be attributed | Rejected |
| C. More receipts (e.g. 32, 8 per tag) | Steadier numbers, but 64 free-tier calls instead of 40 | Rejected (time + rate limits) |

The generator itself has one sensible approach: Pillow drawing from seed 42, as the spec says.

## Decisions and corrections

### Spec 01 — receipts
1. **Tags (option A):** r01–r05 `clean`, r06–r10 `indian_commas`, r11–r15 `split_tax`,
   r16–r20 `noisy`. Exactly one tag each. *(ordering is a builder's call: easy to read in the UI grid)*
2. **Clean is a strict baseline:** no discount line, date printed `DD/MM/YYYY`, plain amounts.
   The other date formats (`05/12/26`, `5-Dec-2026`, `2026.12.05`, `05 DEC 2026`) and the
   discount lines appear only on the 15 non-clean receipts. *(builder's call; spec said "some")*
3. **Font order:** `DejaVuSansMono.ttf` → `C:/Windows/Fonts/consola.ttf` →
   `C:/Windows/Fonts/CascadiaMono.ttf` → `C:/Windows/Fonts/cour.ttf`. Pillow's
   `load_default` is **not** used: verified on this machine it is not monospace and draws `₹`
   as a box. The script fails loudly if no font in the list renders `₹`
   (compare the glyph mask against a known-missing codepoint).
4. **Split tax:** two lines, CGST and SGST, each at half the rate (9%+9% or 2.5%+2.5%),
   each rounded to 2 decimals independently. Truth `tax` = sum of the two printed values.
5. **Truth comes from printed values:** every amount is rounded to 2 decimals before it is
   printed, and truth tax/total are computed from those printed numbers
   (total = subtotal − discount + tax; tax on subtotal, as the spec says).
6. **Indian commas:** prices scaled so totals land in ₹10,000–₹2,00,000; total *and* line
   amounts printed with lakh grouping and `₹` (`indian_format`).
7. **Noisy:** rotate 2–5° with `expand=True` and white fill, light Gaussian blur, a few grey specks.
8. **Self-check built into the script:** after generating, re-parse each receipt's printed
   lines and assert they match `truth.json`; assert exactly 5 receipts per tag and 20 total.
   Then visually inspect at least one receipt per tag.

### Spec 02 — marking (date bug found during design)
9. **Year-first dates:** `dateutil.parser.parse(s, dayfirst=True)` was verified to turn
   `2026.12.05` and `2026-12-05` into **2026-05-12**. The likely AI answer format (ISO) would
   be marked wrong. Rule: if the cleaned string starts with a 4-digit year, parse year-first
   (`yearfirst=True, dayfirst=False`); otherwise `dayfirst=True`. Covered by unit tests for
   all five printed formats plus ISO.

### Spec 02 — models
10. Gemini 2.5 model ids may be retired by December 2026. Before running spec 02, list the
    available models with the API key and put the current Flash / Flash-Lite ids in `config.py`.

## Constraints
- Python 3.13 on Windows (Git Bash / PowerShell); Pillow and dateutil not yet installed.
- Repo: `C:\Users\Varun\OneDrive\Desktop\ai-report-card` (OneDrive may slow down or lock
  `node_modules` and `results.db`; move the repo if that bites).
- Gemini free tier: sequential calls with `SLEEP_SECONDS` between them.
- API key only in environment variables.

## Left to the builder
Exact shop list, item names and price ranges, address lines, image height maths, blur radius
and speck count, which non-clean receipts get which date format and a discount — all
deterministic from seed 42.

## Known limits (accepted)
- Discounts and date formats are not tagged, so the by-tag table does not isolate them.
- Each by-tag cell is out of 5 receipts.
