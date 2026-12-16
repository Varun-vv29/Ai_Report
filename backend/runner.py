"""Spec 02: run every setup on every receipt, saving each answer as soon as it arrives.

Resume: a (receipt_id, setup) pair that already has a row is skipped.
Run: python runner.py
"""
import json
import os
import sqlite3
import sys
import threading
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
  model_used TEXT,        -- the model that actually answered (main model or a fallback)
  PRIMARY KEY (receipt_id, setup)
)
"""

_client = None
_client_lock = threading.Lock()  # uploads call two models at once; build one client only


def connect() -> sqlite3.Connection:
    config.DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DB_FILE)
    con.row_factory = sqlite3.Row
    return con


def init_db() -> None:
    con = connect()
    try:
        con.execute(SCHEMA)
        columns = {r["name"] for r in con.execute("PRAGMA table_info(results)")}
        if "model_used" not in columns:  # databases from before the fallback feature
            con.execute("ALTER TABLE results ADD COLUMN model_used TEXT")
        for s in config.SETUPS:
            con.execute("UPDATE results SET model_used = ? WHERE model_used IS NULL AND setup = ?",
                        (s["model"], s["id"]))
        con.commit()
    finally:
        con.close()


def load_truth() -> list[dict]:
    return json.loads(config.TRUTH_FILE.read_text(encoding="utf-8"))


NO_KEY_MESSAGE = (
    "No Gemini API key found. Put the line GEMINI_API_KEY=your-key in backend/.env "
    "(copy backend/.env.example), then try again."
)


def require_api_key() -> None:
    """Stop before any call if no key is set, instead of saving a failed answer per receipt."""
    if not any((os.environ.get(name) or "").strip() for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY")):
        raise RuntimeError(NO_KEY_MESSAGE)


def call_gemini(model: str, img_bytes: bytes) -> str:
    global _client
    from google import genai
    from google.genai import types

    with _client_lock:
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
    # Bad JSON first: a decode error's message can contain "429" as a character position.
    if isinstance(exc, json.JSONDecodeError) or (isinstance(exc, ValueError) and message == "bad_json"):
        return "bad_json"
    if "429" in message or "RESOURCE_EXHAUSTED" in message:
        return "rate_limit"
    lowered = message.lower()
    if isinstance(exc, TimeoutError) or any(w in lowered for w in ("timeout", "timed out", "deadline")):
        return "timeout"
    if "404" in message or "NOT_FOUND" in message:
        return "model_not_found"
    if "503" in message or "UNAVAILABLE" in message or "overloaded" in lowered:
        return "overloaded"
    return message[:200] or type(exc).__name__


UNAVAILABLE = ("rate_limit", "timeout", "model_not_found", "overloaded")


def _error_labels(error: str) -> list[str]:
    """Labels in a stored error: 'timeout' or 'gemini-x: rate_limit; gemini-y: overloaded'."""
    return [part.rsplit(": ", 1)[-1] for part in (error or "").split("; ")]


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
        if kind == "unavailable":
            targets = [(r["receipt_id"], r["setup"]) for r in failed
                       if all(label in UNAVAILABLE for label in _error_labels(r["error"]))
                       or classify_error(Exception(r["error"] or "")) in UNAVAILABLE]
        else:
            targets = [(r["receipt_id"], r["setup"]) for r in failed
                       if classify_error(Exception(r["error"] or "")) == kind]
        con.executemany("DELETE FROM results WHERE receipt_id = ? AND setup = ?", targets)
        con.commit()
        return len(targets)
    finally:
        con.close()


def is_unavailable(exc: Exception) -> bool:
    """True when the model could not answer at all, so a fallback model should try."""
    return classify_error(exc) in UNAVAILABLE


def _skip_for_run(exc: Exception) -> bool:
    """Quota and missing-model errors won't clear up within a run; overload and timeouts might."""
    return classify_error(exc) in ("rate_limit", "model_not_found")


def _save(receipt_id, setup, model_used, status, error, raw, values, latency_ms) -> None:
    con = connect()
    try:
        con.execute(
            "INSERT INTO results (receipt_id, setup, model_used, status, error, raw_response, shop, date,"
            " tax, total, latency_ms, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (receipt_id, setup, model_used, status, error, raw, values.get("shop"), values.get("date"),
             values.get("tax"), values.get("total"), latency_ms, datetime.now(timezone.utc).isoformat()),
        )
        con.commit()
    finally:
        con.close()


def _answer(setup: dict, img_bytes: bytes, call_model, skip: dict) -> tuple:
    """Try the main model, then each fallback. Returns (model, status, error, raw, values, latency_ms)."""
    chain = [setup["model"], *setup.get("fallbacks", [])]
    candidates = [m for m in chain if m not in skip] or chain[:1]
    last = None
    causes = [(m, skip[m]) for m in chain if m in skip]  # models already out for this run
    for model in candidates:
        raw, latency_ms = None, None
        try:
            start = time.perf_counter()
            raw = call_model(model, img_bytes)
            latency_ms = int((time.perf_counter() - start) * 1000)
            return model, "ok", None, raw, parse_answer(raw), latency_ms
        except Exception as exc:  # one bad receipt must not stop the run; Ctrl+C still does
            last = (model, "failed", classify_error(exc), raw, {}, latency_ms)
            if not is_unavailable(exc):
                return last  # the model answered badly: that is its own result, no fallback
            if model not in skip:
                causes.append((model, classify_error(exc)))
            if _skip_for_run(exc):
                skip[model] = classify_error(exc)
    # Every model was unavailable: keep each one's reason unless they were all the same.
    if len({label for _, label in causes}) > 1:
        last = (*last[:2], "; ".join(f"{m}: {label}" for m, label in causes), *last[3:])
    return last


def run_all(progress_callback=None, call_model=call_gemini, sleep=time.sleep) -> None:
    if call_model is call_gemini:
        require_api_key()
    init_db()
    truth = load_truth()
    con = connect()
    try:
        done = {(r["receipt_id"], r["setup"]) for r in con.execute("SELECT receipt_id, setup FROM results")}
    finally:
        con.close()

    skip: dict[str, str] = {}  # model -> reason, for models out of quota or missing for this run
    for receipt in truth:
        img_bytes = None
        for setup in config.SETUPS:
            if (receipt["id"], setup["id"]) in done:
                continue
            if img_bytes is None:
                img_bytes = (config.RECEIPTS_DIR / receipt["file"]).read_bytes()
            _save(receipt["id"], setup["id"], *_answer(setup, img_bytes, call_model, skip))
            if progress_callback:
                progress_callback(get_progress())
            sleep(config.SLEEP_SECONDS)


def main(argv: list[str]) -> None:
    try:
        require_api_key()  # before clearing anything, so a missing key loses no saved answers
    except RuntimeError as exc:
        sys.exit(str(exc))
    if "--retry-timeouts" in argv:
        print(f"Cleared {clear_failures('timeout')} timed-out answers; retrying them.")
    if "--retry-rate-limits" in argv:
        print(f"Cleared {clear_failures('rate_limit')} rate-limited answers; retrying them.")
    if "--retry-unavailable" in argv:
        print(f"Cleared {clear_failures('unavailable')} answers no model could give; retrying them.")
    run_all(progress_callback=print)
    print("Done.")


if __name__ == "__main__":
    main(sys.argv[1:])
