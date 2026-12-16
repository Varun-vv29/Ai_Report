# AI Report Card — Master Plan

> Give this file to your coding agent first. Then build one spec at a time: 01 → 02 → 03 → 04.

## Goal
Two AI setups sit the same "exam" of 20 made-up receipts. A marker grades their answers
(shop, date, tax, total) fairly against known correct answers. A web page shows the scores,
speed, failures and every single receipt. A short recommendation says which AI to choose.

## The two setups
| id | model | input |
|---|---|---|
| `flash` | Gemini Flash (e.g. `gemini-2.5-flash`) | receipt image + same prompt |
| `lite`  | Gemini Flash-Lite (e.g. `gemini-2.5-flash-lite`) | receipt image + same prompt |

Check the exact model names in Google AI Studio before starting. Setups live in one list in
`backend/config.py`, so adding a model is one line.

## Tech stack
- **Python 3.11+**: all backend logic
- **Pillow**: draws the fake receipts
- **google-genai**: Gemini API (free tier)
- **SQLite** (`sqlite3`, built in): saves every answer; makes resume work
- **python-dateutil** + **difflib** (built in): fair marking
- **FastAPI + uvicorn**: API for the frontend
- **React + Vite + Tailwind**: one-page UI
- Hosting: backend on **Render**, frontend on **Vercel**, code on **public GitHub**

## Shared data format (do not change)
Correct answers and AI answers use the same shape:
```json
{ "shop": "Sharma General Store", "date": "2026-12-05", "tax": 54.00, "total": 1134.00 }
```
- `date` in truth is always ISO `YYYY-MM-DD`
- `tax` = total tax on the receipt (CGST + SGST added together if split)
- `total` = final amount paid (Grand Total, after discount)

## Folder layout
```
ai-report-card/
  backend/
    config.py          # setups, prompt, paths, sleep time
    make_receipts.py   # spec 01
    runner.py          # spec 02
    marking.py         # spec 02
    scores.py          # spec 02
    api.py             # spec 03
    requirements.txt
    data/
      receipts/r01.png ... r20.png
      truth.json
      results.db
  frontend/            # spec 04
  README.md
```

## The prompt (same for both setups; shown publicly in the UI)
```
You are reading a photo of a shop receipt.
Return ONLY a JSON object with exactly these keys:
"shop": the shop name as printed,
"date": the receipt date as printed,
"tax": the total tax amount (add up all tax lines),
"total": the final amount paid (grand total after discounts).
If a value is not visible, use null.
```

## Requirement → where it is handled
| Requirement | Where |
|---|---|
| 20+ made-up receipts with correct answers | `make_receipts.py` → `truth.json` |
| Run both on all receipts from one screen | Run button → `POST /run` → `runner.py` |
| Accuracy per field + time taken | `scores.py` → scoreboard |
| Fair marking ("1,000.00" = "1000") | `marking.py` |
| View one receipt: truth + both answers | Receipt viewer → `GET /receipt/{id}` |
| One receipt fails → continue, count as failure | `try/except` per call in `runner.py` |
| Resume after interruption | SQLite primary key + skip already-done pairs |
| Recommendation | `README.md` + recommendation card in UI |

## Transparency (show it online)
- Public repo: code, prompt, marking rules, receipt images, `truth.json`
- UI shows raw AI answer, cleaned value and why it was marked ✓/✗
- Failures listed with cause (timeout / bad JSON / rate limit)
- CSV download of all results
- `random.seed(42)`, so anyone can regenerate the exact same receipts
- API key only in environment variables, never in code

## Timeline (1 person, 2 hours)
| Time | Task |
|---|---|
| 0:00–0:20 | Spec 01: receipts + truth.json |
| 0:20–0:50 | Spec 02: runner, marking, scores (test from command line) |
| 0:50–1:05 | Spec 03: API, start the full run in the background |
| 1:05–1:45 | Spec 04: React UI |
| 1:45–2:00 | Deploy, write recommendation in README, submit |

**Fallback:** if the API is not working by 1:05, use a single Streamlit `app.py` instead of 03 + 04.

## Demo script (2 min)
1. "Both AIs sit the same exam: 20 receipts with hard cases."
2. Show the scoreboard and the by-tag table: "Lite struggles with split tax."
3. Open one receipt: raw answers, cleaned values, ✓/✗ with reason.
4. Press Run with a fresh run, stop the backend, restart it: "Resuming 27/40."
5. Point to a counted failure (e.g. rate limit).
6. Recommendation + "everything is public; check our marking yourself."
