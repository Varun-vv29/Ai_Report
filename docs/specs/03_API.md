# Spec 03 — FastAPI backend

File: `backend/api.py`. Run: `uvicorn api:app --reload --port 8000`

## Setup
- CORS: allow all origins (demo app)
- Serve receipt images: `app.mount("/receipts", StaticFiles(directory=RECEIPTS_DIR))`
- Run the test in a background thread so `/run` returns immediately; keep a global
  `running = True/False` flag so two runs cannot start at once

## Endpoints
| Method | Path | Returns |
|---|---|---|
| POST | `/run` | `{"started": true}` (or `{"started": false, "reason": "already running"}`) — resumes from saved rows |
| POST | `/reset` | clears results (for a fresh demo); refuse while running |
| GET | `/progress` | `{"running": true, "flash": {"done": 12, "total": 20}, "lite": {...}}` |
| GET | `/summary` | output of `scores.get_summary()` |
| GET | `/receipts-list` | `[{"id": "r01", "tags": [...], "flash_ok": true, "lite_ok": false}]` (ok = all 4 correct) |
| GET | `/receipt/{id}` | output of `scores.get_receipt(id)` + `image_url` |
| GET | `/config` | setups, PROMPT, marking rules as text (for transparency panel) |
| GET | `/export.csv` | CSV download |

## Deploy (Render)
- Build: `pip install -r requirements.txt`
- Start: `uvicorn api:app --host 0.0.0.0 --port $PORT`
- Env var: `GEMINI_API_KEY`
- Commit `results.db` from your full local run, so the live site already shows results
  (Render's disk resets on redeploy)

## Done when
- `/docs` opens and every endpoint returns data
- Start `/run`, kill uvicorn, restart, `/run` again → `/progress` continues from where it was
