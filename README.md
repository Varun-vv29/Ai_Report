# AI Report Card

**Two AIs. Same exam. Fair marking.**
Tests two Gemini models on 20 made-up shop receipts and grades how well each reads the
shop name, date, tax and total.

🔗 Live app: <VERCEL_URL> · API docs: <RENDER_URL>/docs

## How it works
1. `make_receipts.py` draws 20 fake receipts (seed 42, reproducible), saves the correct answers in
   `truth.json`, and checks that every answer matches what is printed on the receipt.
2. Both models get the same image and the same prompt, and must return JSON.
3. Every answer is saved to SQLite right away, so an interrupted test resumes where it stopped.
4. If one receipt fails (timeout, bad JSON, rate limit), it is counted as a failure and the test continues.
5. If a model is unavailable (out of quota, retired, overloaded or timed out after 120 s), a backup
   model from the same family answers instead. Backup answers count in the score and are labelled
   with the model that gave them (on the page, in the receipt viewer and in the CSV).
6. A fair marker cleans values before comparing:
   - Amounts: `₹1,000.00` = `1000`
   - Dates: `05/12/26` = `5 Dec 2026` (day first); dates that start with the year
     (`2026-12-05`, `2026.12.05`) are read year-month-day
   - Shop names: case, punctuation and "Pvt Ltd" ignored; ≥ 85% similar counts as correct
7. The web page shows scores, speed, failures, accuracy by receipt type, and every single receipt.

## Hard cases in the exam (5 receipts each, one type per receipt)
| Tag | What it tests |
|---|---|
| clean | Baseline: plain amounts, `DD/MM/YYYY` dates, no discount |
| indian_commas | ₹1,23,456.00 style amounts |
| split_tax | CGST + SGST must be added |
| noisy | Rotated 2–5°, blurred, speckled receipts |

Non-clean receipts also mix date formats (`05/12/26`, `5-Dec-2026`, `2026.12.05`, `05 DEC 2026`)
and some have a discount line, so Subtotal ≠ Grand Total.

## Results
| | Flash (`gemini-3.5-flash`) | Lite (`gemini-3.5-flash-lite`) |
|---|---|---|
| All 4 correct | 100% | 100% |
| Shop / Date / Tax / Total | 100 / 100 / 100 / 100 | 100 / 100 / 100 / 100 |
| Avg time | 20.8 s | 2.2 s |
| Max time | 90.2 s | 4.7 s |
| Failures | 0 | 0 |
| Answered by | 17 by `gemini-3.5-flash`, 3 by backup `gemini-3.8-flash` | 20 by `gemini-3.5-flash-lite` |

Every receipt type (clean, indian_commas, split_tax, noisy) scored 100% for both.

**About the 3 backup answers:** Flash hit the free tier's 20-requests-per-day limit, so receipts
r16, r18 and r20 were answered by `gemini-3.8-flash`. Flash's own 17 answers were all correct and
averaged 23.5 s (the backup averaged 5.6 s, which pulls Flash's overall average down to 20.8 s).

## Recommendation
**We choose: Lite (`gemini-3.5-flash-lite`).**
Both models read every field of every receipt correctly, including lakh-comma amounts, split
CGST/SGST tax and rotated, blurred receipts, so accuracy doesn't separate them on this exam.
Speed does: Lite averaged 2.2 s per receipt against Flash's 20.8 s (23.5 s for Flash's own model),
and Flash's slowest answer took 90 s. Lite is about 9× faster at the same accuracy, and Flash
also needed a backup model after running out of free-tier quota.

## Transparency
Everything is public: code, prompt (`backend/config.py`), marking rules (`backend/marking.py`),
receipt images and correct answers (`backend/data/`), raw AI answers and which model gave each
(in the app and the CSV export).

## Run locally
```bash
cd backend
python -m venv ../.venv && ../.venv/Scripts/python -m pip install -r requirements.txt   # Windows
cp .env.example .env             # then put your key after GEMINI_API_KEY= in backend/.env
python make_receipts.py          # receipts + truth.json (self-checking)
python runner.py                 # run the exam; Ctrl+C any time, re-run to resume
python runner.py --retry-unavailable   # retry answers no model could give (e.g. quota)
python -m pytest tests           # 62 backend tests; they never use your key or your results
uvicorn api:app --port 8000      # add ALLOW_RUN=1 to backend/.env to show Run test / Clear results
                                 # add ALLOW_TRY=1 to show "Try your own" (upload a receipt; nothing saved)
cd ../frontend && npm install && npm test && npm run dev   # VITE_API_URL defaults to :8000
```

**API key:** keep it in `backend/.env`. Git ignores that file, and only this app reads it.
A `GEMINI_API_KEY` already set in the environment takes priority over the file, which is how a host
such as Render supplies it. Never put the key in the frontend: `VITE_` variables are visible to every visitor.
If no key is found, `runner.py` and the Run test button stop with a message instead of recording failures.

## Tech stack
Python · Pillow · Gemini API (google-genai) · SQLite · FastAPI · React + Vite + Tailwind

## Scaling
New model = one line in `config.py` (with its backup list) · more receipts = more data, same code ·
resume makes big runs safe · SQLite → Postgres and parallel calls without design changes.
