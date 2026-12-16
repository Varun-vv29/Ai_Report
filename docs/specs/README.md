# AI Report Card

**Two AIs. Same exam. Fair marking.**
Tests two Gemini models on 20 made-up shop receipts and grades how well each reads the
shop name, date, tax and total.

🔗 Live app: <VERCEL_URL> · API docs: <RENDER_URL>/docs

## How it works
1. `make_receipts.py` draws 20 fake receipts (seed 42, reproducible) and saves the correct answers in `truth.json`.
2. Both models get the same image and the same prompt, and must return JSON.
3. Every answer is saved to SQLite right away, so an interrupted test resumes where it stopped.
4. If one receipt fails (timeout, bad JSON, rate limit), it is counted as a failure and the test continues.
5. A fair marker cleans values before comparing:
   - Amounts: `₹1,000.00` = `1000`
   - Dates: `05/12/26` = `5 Dec 2026` (day first)
   - Shop names: case, punctuation and "Pvt Ltd" ignored; ≥ 85% similar counts as correct
6. The web page shows scores, speed, failures, accuracy by receipt type, and every single receipt.

## Hard cases in the exam
| Tag | What it tests |
|---|---|
| clean | Baseline |
| indian_commas | ₹1,23,456.00 style amounts |
| split_tax | CGST + SGST must be added |
| noisy | Rotated, blurred receipts |

## Results
| | Flash | Lite |
|---|---|---|
| All 4 correct | __% | __% |
| Shop / Date / Tax / Total | __ / __ / __ / __ | __ / __ / __ / __ |
| Avg time | __ s | __ s |
| Failures | __ | __ |

## Recommendation
**We choose: ____.**
<2–4 sentences: which one, by how much, where the other one failed (use the by-tag table), and the speed trade-off.>

## Transparency
Everything is public: code, prompt (`backend/config.py`), marking rules (`backend/marking.py`),
receipt images and correct answers (`backend/data/`), raw AI answers (in the app and CSV export).

## Run locally
```bash
cd backend
pip install -r requirements.txt
export GEMINI_API_KEY=your_key
python make_receipts.py
uvicorn api:app --port 8000
cd ../frontend && npm install && npm run dev
```

## Tech stack
Python · Pillow · Gemini API (google-genai) · SQLite · FastAPI · React + Vite + Tailwind

## Scaling
New model = one line in `config.py` · more receipts = more data, same code ·
resume makes big runs safe · SQLite → Postgres and parallel calls without design changes.
