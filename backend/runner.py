"""Spec 02: run every setup on every receipt, saving each answer as soon as it arrives.

Resume: a (receipt_id, setup) pair that already has a row is skipped.
Run: python runner.py
"""
import json
import sqlite3
import time
from datetime import datetime, timezone

import config

FIELDS = ("shop", "date", "tax", "total")

SCHEMA = """
CREATE TABLE IF NOT EXISTS results (
  receipt_id TEXT, setup TEXT,
  status TEXT,
  error TEXT,
  raw_response TEXT,
  shop TEXT, date TEXT, tax TEXT, total TEXT,
  latency_ms INTEGER,
  created_at TEXT,
  PRIMARY KEY (receipt_id, setup)
)
"""

_client = None


def connect() -> sqlite3.Connection:
    config.DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DB_FILE)
    con.row_factory = sqlite3.Row
    return con


def init_db() -> None:
    con = connect()
    try:
        con.execute(SCHEMA)
        con.commit()
    finally:
        con.close()


def load_truth() -> list[dict]:
    return json.loads(config.TRUTH_FILE.read_text(encoding="utf-8"))


def call_gemini(model: str, img_bytes: bytes) -> str:
    global _client
    from google import genai
    from google.genai import types

    if _client is None:
        _client = genai.Client(http_options=types.HttpOptions(timeout=config.REQUEST_TIMEOUT_MS))
    resp = _client.models.generate_content(
        model=model,
        contents=[types.Part.from_bytes(data=img_bytes, mime_type="image/png"), config.PROMPT],
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0),
    )
    return resp.text


def parse_answer(text: str) -> dict:
    data = json.loads(text)
    if isinstance(data, list) and len(data) == 1 and isinstance(data[0], dict):
        data = data[0]
    if not isinstance(data, dict):
        raise ValueError("bad_json")
    return {f: (None if data.get(f) is None else str(data.get(f))) for f in FIELDS}


def classify_error(exc: Exception) -> str:
    message = str(exc)
    if "429" in message or "RESOURCE_EXHAUSTED" in message:
        return "rate_limit"
    if isinstance(exc, json.JSONDecodeError) or (isinstance(exc, ValueError) and message == "bad_json"):
        return "bad_json"
    lowered = message.lower()
    if isinstance(exc, TimeoutError) or any(w in lowered for w in ("timeout", "timed out", "deadline")):
        return "timeout"
    return message[:200] or type(exc).__name__


def get_progress() -> dict[str, dict]:
    init_db()
    total = len(load_truth())
    con = connect()
    try:
        done = dict(con.execute("SELECT setup, COUNT(*) FROM results GROUP BY setup").fetchall())
    finally:
        con.close()
    return {s["id"]: {"done": done.get(s["id"], 0), "total": total} for s in config.SETUPS}


def reset() -> None:
    init_db()
    con = connect()
    try:
        con.execute("DELETE FROM results")
        con.commit()
    finally:
        con.close()


def clear_failures(kind: str) -> int:
    """Delete failed rows of one kind (e.g. 'timeout') so the next run_all retries them.

    Rows are matched by re-classifying their stored error, so older raw messages such as
    'The read operation timed out' count as 'timeout' too. Returns how many were cleared.
    """
    init_db()
    con = connect()
    try:
        failed = con.execute("SELECT receipt_id, setup, error FROM results WHERE status = 'failed'").fetchall()
        targets = [(r["receipt_id"], r["setup"]) for r in failed
                   if classify_error(Exception(r["error"] or "")) == kind]
        con.executemany("DELETE FROM results WHERE receipt_id = ? AND setup = ?", targets)
        con.commit()
        return len(targets)
    finally:
        con.close()


def _save(receipt_id, setup, status, error, raw, values, latency_ms) -> None:
    con = connect()
    try:
        con.execute(
            "INSERT INTO results VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (receipt_id, setup, status, error, raw, values.get("shop"), values.get("date"),
             values.get("tax"), values.get("total"), latency_ms, datetime.now(timezone.utc).isoformat()),
        )
        con.commit()
    finally:
        con.close()


def run_all(progress_callback=None, call_model=call_gemini, sleep=time.sleep) -> None:
    init_db()
    truth = load_truth()
    con = connect()
    try:
        done = {(r["receipt_id"], r["setup"]) for r in con.execute("SELECT receipt_id, setup FROM results")}
    finally:
        con.close()

    for receipt in truth:
        img_bytes = None
        for setup in config.SETUPS:
            if (receipt["id"], setup["id"]) in done:
                continue
            if img_bytes is None:
                img_bytes = (config.RECEIPTS_DIR / receipt["file"]).read_bytes()
            raw, latency_ms = None, None
            try:
                start = time.perf_counter()
                raw = call_model(setup["model"], img_bytes)
                latency_ms = int((time.perf_counter() - start) * 1000)
                values = parse_answer(raw)
                _save(receipt["id"], setup["id"], "ok", None, raw, values, latency_ms)
            except Exception as exc:  # one bad receipt must not stop the run; Ctrl+C still does
                _save(receipt["id"], setup["id"], "failed", classify_error(exc), raw, {}, latency_ms)
            if progress_callback:
                progress_callback(get_progress())
            sleep(config.SLEEP_SECONDS)


if __name__ == "__main__":
    import sys

    if "--retry-timeouts" in sys.argv:
        print(f"Cleared {clear_failures('timeout')} timed-out answers; retrying them.")
    run_all(progress_callback=print)
    print("Done.")
