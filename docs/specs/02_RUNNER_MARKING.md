# Spec 02 — Runner, marking, scores

Files: `backend/config.py`, `runner.py`, `marking.py`, `scores.py`
Install: `pip install google-genai python-dateutil fastapi uvicorn`
Key: `export GEMINI_API_KEY=...` (never commit it)

## config.py
```python
SETUPS = [
    {"id": "flash", "model": "gemini-2.5-flash"},
    {"id": "lite",  "model": "gemini-2.5-flash-lite"},
]
PROMPT = "..."          # copy from PLAN.md
SLEEP_SECONDS = 5       # free tier rate limit
DATA_DIR, RECEIPTS_DIR, TRUTH_FILE, DB_FILE = ...
```

## runner.py
SQLite table (create if missing):
```sql
CREATE TABLE IF NOT EXISTS results (
  receipt_id TEXT, setup TEXT,
  status TEXT,            -- 'ok' or 'failed'
  error TEXT,             -- 'timeout' / 'bad_json' / 'rate_limit' / other message
  raw_response TEXT,      -- exactly what the AI returned
  shop TEXT, date TEXT, tax TEXT, total TEXT,   -- AI values as given (strings)
  latency_ms INTEGER,
  created_at TEXT,
  PRIMARY KEY (receipt_id, setup)
);
```

`run_all(progress_callback=None)`:
1. Load `truth.json`
2. For each receipt, for each setup:
   - If a row exists for (receipt_id, setup) → **skip** (this is the resume)
   - Time the call, send image bytes + PROMPT, ask for JSON (`response_mime_type="application/json"`, `temperature=0`)
   - `try/except` around everything: on error save `status='failed'` with a short `error` cause
     (`429` in message → `rate_limit`, JSON parse error → `bad_json`)
   - Insert the row **right after each call** (not at the end)
   - `time.sleep(SLEEP_SECONDS)`
3. Also `get_progress()` → `{"flash": {"done": 12, "total": 20}, "lite": {...}}`
4. `reset()` → delete all rows (for a fresh demo run)

Gemini call (google-genai):
```python
from google import genai
from google.genai import types
client = genai.Client()  # reads GEMINI_API_KEY
resp = client.models.generate_content(
    model=model,
    contents=[types.Part.from_bytes(data=img_bytes, mime_type="image/png"), PROMPT],
    config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0),
)
text = resp.text
```

## marking.py (fair marking; each function returns `(correct, ai_clean, truth_clean, note)`)
| Field | Rule |
|---|---|
| Amount (tax, total) | Remove `₹`, `Rs`, `INR`, spaces, all commas → `float`; correct if difference ≤ 0.01 |
| Date | `dateutil.parser.parse(text, dayfirst=True)` → `YYYY-MM-DD`; compare with truth |
| Shop | lowercase, `&` → `and`, remove punctuation and words `pvt`, `ltd`, `private`, `limited`; correct if `difflib.SequenceMatcher` ratio ≥ 0.85 |

- If AI value is null/empty or cannot be parsed → wrong, note `"could not read value"`
- `note` is a readable string for the UI, e.g. `"₹1,00,000.00 → 100000.00 = 100000.00 ✓"`
- `mark_receipt(truth, row)` → dict per field. If `row.status == 'failed'` → all 4 fields wrong, note = error

## scores.py
`get_summary()` returns per setup:
- `accuracy` per field (shop/date/tax/total) as %
- `all_correct` % (receipts with all 4 fields right)
- `failures` count + list of (receipt_id, error)
- `avg_latency_ms`, `max_latency_ms` (successful calls only)
- `by_tag`: accuracy (all-4-correct %) per tag
- `recommendation`: rule — pick higher `all_correct`; if gap < 5 points and the other is ≥ 2× faster, pick the faster one; return the pick + a one-line reason built from the numbers

`get_receipt(id)` → truth, tags, image file name, and for each setup: raw_response, status, error, latency, marks per field.

`export_csv()` → one row per (receipt, setup) with all values and ✓/✗.

## Done when
- `python runner.py` runs all 40 calls; Ctrl+C halfway and re-run → it continues, does not repeat
- `python scores.py` prints a sensible summary
