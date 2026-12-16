import json
import sqlite3

import pytest

import config
import runner

ANSWER = json.dumps({"shop": "A1 Medicals", "date": "05/12/2026", "tax": 54, "total": 1134})


def no_sleep(seconds):
    pass


def rows():
    con = sqlite3.connect(config.DB_FILE)
    try:
        return con.execute("SELECT receipt_id, setup, status, error, tax FROM results").fetchall()
    finally:
        con.close()


def test_runs_every_pair_and_stores_strings(tmp_data):
    runner.run_all(call_model=lambda m, b: ANSWER, sleep=no_sleep)
    assert len(rows()) == 6 and all(r[2] == "ok" and r[4] == "54" for r in rows())
    assert runner.get_progress() == {"flash": {"done": 3, "total": 3}, "lite": {"done": 3, "total": 3}}


def test_resume_does_not_repeat(tmp_data):
    calls = []

    def flaky(m, b):
        if len(calls) == 4:
            raise KeyboardInterrupt
        calls.append(m)
        return ANSWER

    with pytest.raises(KeyboardInterrupt):
        runner.run_all(call_model=flaky, sleep=no_sleep)
    assert len(rows()) == 4
    later = []
    runner.run_all(call_model=lambda m, b: later.append(m) or ANSWER, sleep=no_sleep)
    assert len(later) == 2 and len(rows()) == 6


FLASH_CHAIN = 1 + len(config.SETUPS[0]["fallbacks"])
LITE_CHAIN = 1 + len(config.SETUPS[1]["fallbacks"])


def test_one_failure_is_recorded_and_run_continues(tmp_data):
    # r01: every Flash model is out of quota, then Lite answers with bad JSON.
    replies = iter([Exception("429 RESOURCE_EXHAUSTED")] * FLASH_CHAIN + ["not json"])

    def model(m, b):
        r = next(replies, ANSWER)
        if isinstance(r, Exception):
            raise r
        return r

    runner.run_all(call_model=model, sleep=no_sleep)
    errors = sorted(r[3] for r in rows() if r[2] == "failed")
    assert errors == ["bad_json", "rate_limit"] and len(rows()) == 6


def test_progress_callback_called_after_each_insert(tmp_data):
    seen = []
    runner.run_all(progress_callback=seen.append, call_model=lambda m, b: ANSWER, sleep=no_sleep)
    assert len(seen) == 6 and seen[-1]["lite"]["done"] == 3


def test_parse_answer_tolerates_list_extra_and_missing_keys():
    assert runner.parse_answer('[{"shop": "X", "total": 5, "extra": 1}]') == {
        "shop": "X", "date": None, "tax": None, "total": "5"}
    with pytest.raises(ValueError):
        runner.parse_answer('"just a string"')


def test_classify_error():
    assert runner.classify_error(TimeoutError()) == "timeout"
    assert runner.classify_error(Exception("Deadline exceeded")) == "timeout"
    assert runner.classify_error(Exception("The read operation timed out")) == "timeout"
    assert runner.classify_error(json.JSONDecodeError("x", "", 0)) == "bad_json"
    assert runner.classify_error(Exception("429 RESOURCE_EXHAUSTED")) == "rate_limit"
    assert runner.classify_error(ValueError("bad_json")) == "bad_json"


def test_retry_timeouts_reruns_only_timed_out_rows(tmp_data):
    # r01: every Flash model times out, then every Lite model is out of quota.
    replies = iter([Exception("The read operation timed out")] * FLASH_CHAIN
                   + [Exception("429 RESOURCE_EXHAUSTED")] * LITE_CHAIN)

    def model(m, b):
        r = next(replies, ANSWER)
        if isinstance(r, Exception):
            raise r
        return r

    runner.run_all(call_model=model, sleep=no_sleep)
    assert sorted(r[3] for r in rows() if r[2] == "failed") == ["rate_limit", "timeout"]
    assert runner.clear_failures("timeout") == 1
    again = []
    runner.run_all(call_model=lambda m, b: again.append(m) or ANSWER, sleep=no_sleep)
    assert len(again) == 1
    assert [r[3] for r in rows() if r[2] == "failed"] == ["rate_limit"]


PRIMARY = {s["id"]: s["model"] for s in config.SETUPS}
FIRST_BACKUP = {s["id"]: s["fallbacks"][0] for s in config.SETUPS}


def model_used_rows():
    con = sqlite3.connect(config.DB_FILE)
    try:
        return con.execute("SELECT receipt_id, setup, status, model_used FROM results").fetchall()
    finally:
        con.close()


def test_fallback_answers_when_primary_rate_limited(tmp_data):
    tried = []

    def model(m, b):
        tried.append(m)
        if m == PRIMARY["flash"]:
            raise Exception("429 RESOURCE_EXHAUSTED quota exceeded")
        return ANSWER

    runner.run_all(call_model=model, sleep=no_sleep)
    got = model_used_rows()
    assert len(got) == 6 and all(r[2] == "ok" for r in got)
    assert {r[3] for r in got if r[1] == "flash"} == {FIRST_BACKUP["flash"]}
    assert {r[3] for r in got if r[1] == "lite"} == {PRIMARY["lite"]}
    assert tried.count(PRIMARY["flash"]) == 1  # skipped for the rest of the run


def test_bad_json_does_not_fall_back(tmp_data):
    tried = []
    runner.run_all(call_model=lambda m, b: tried.append(m) or "not json", sleep=no_sleep)
    assert set(tried) == {PRIMARY["flash"], PRIMARY["lite"]}
    assert all(r[2] == "failed" for r in model_used_rows())


def test_all_models_unavailable_records_failure(tmp_data):
    def model(m, b):
        raise Exception("503 UNAVAILABLE: model is overloaded")

    runner.run_all(call_model=model, sleep=no_sleep)
    assert len(rows()) == 6 and all(r[2] == "failed" for r in rows())


def test_is_unavailable():
    assert runner.is_unavailable(Exception("429 RESOURCE_EXHAUSTED"))
    assert runner.is_unavailable(Exception("404 NOT_FOUND models/x is not found"))
    assert runner.is_unavailable(Exception("503 UNAVAILABLE"))
    assert runner.is_unavailable(TimeoutError())
    assert not runner.is_unavailable(json.JSONDecodeError("x", "", 0))


def test_old_rows_backfilled_with_primary_model(tmp_data):
    con = sqlite3.connect(config.DB_FILE)
    con.execute("CREATE TABLE results (receipt_id TEXT, setup TEXT, status TEXT, error TEXT, raw_response TEXT,"
                " shop TEXT, date TEXT, tax TEXT, total TEXT, latency_ms INTEGER, created_at TEXT,"
                " PRIMARY KEY (receipt_id, setup))")
    con.execute("INSERT INTO results VALUES ('r01','lite','ok',NULL,'{}',NULL,NULL,NULL,NULL,5,'x')")
    con.commit()
    con.close()
    runner.init_db()
    assert model_used_rows() == [("r01", "lite", "ok", PRIMARY["lite"])]


def test_timeout_is_120_seconds():
    import config
    assert config.REQUEST_TIMEOUT_MS == 120_000


def test_reset(tmp_data):
    runner.run_all(call_model=lambda m, b: ANSWER, sleep=no_sleep)
    runner.reset()
    assert rows() == [] and runner.get_progress()["flash"]["done"] == 0


def test_backup_lists_exclude_retired_models():
    for s in config.SETUPS:
        assert not any(m.startswith("gemini-2.5") for m in s["fallbacks"]), s["id"]


def test_classify_unavailable_kinds():
    assert runner.classify_error(Exception("404 NOT_FOUND. model is no longer available")) == "model_not_found"
    assert runner.classify_error(Exception("503 UNAVAILABLE. The model is overloaded")) == "overloaded"


def test_chain_failure_records_every_model_cause(tmp_data):
    def model(m, b):
        if m == PRIMARY["flash"]:
            raise Exception("429 RESOURCE_EXHAUSTED")
        if m in config.SETUPS[0]["fallbacks"]:
            raise Exception("503 UNAVAILABLE overloaded")
        return ANSWER

    runner.run_all(call_model=model, sleep=no_sleep)
    errors = {r[3] for r in rows() if r[1] == "flash"}
    chain = config.SETUPS[0]["fallbacks"]
    assert errors == {"; ".join([f"{PRIMARY['flash']}: rate_limit"] + [f"{m}: overloaded" for m in chain])}


def test_clear_unavailable_retries_chain_failures_not_bad_answers(tmp_data):
    replies = iter([Exception("503 UNAVAILABLE")] * FLASH_CHAIN + ["not json"])

    def model(m, b):
        r = next(replies, ANSWER)
        if isinstance(r, Exception):
            raise r
        return r

    runner.run_all(call_model=model, sleep=no_sleep)
    assert runner.clear_failures("unavailable") == 1
    assert [r[3] for r in rows() if r[2] == "failed"] == ["bad_json"]


def test_clear_unavailable_matches_old_raw_messages(tmp_data):
    runner.run_all(call_model=lambda m, b: ANSWER, sleep=no_sleep)
    con = sqlite3.connect(config.DB_FILE)
    con.execute("UPDATE results SET status='failed', error=? WHERE receipt_id='r01' AND setup='flash'",
                ("404 NOT_FOUND. {'error': {'code': 404, 'message': 'This model is no longer available'}}",))
    con.commit()
    con.close()
    assert runner.clear_failures("unavailable") == 1


def test_bad_json_mentioning_429_is_not_a_rate_limit():
    exc = json.JSONDecodeError("Extra data", "x" * 500, 429)
    assert runner.classify_error(exc) == "bad_json"
    assert not runner.is_unavailable(exc)


def test_require_api_key_says_where_to_put_it():
    with pytest.raises(RuntimeError, match=r"backend/\.env"):
        runner.require_api_key()


def test_require_api_key_accepts_google_api_key_too(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "k")
    runner.require_api_key()


def test_blank_api_key_counts_as_missing(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "   ")
    with pytest.raises(RuntimeError):
        runner.require_api_key()


def test_run_without_key_stops_before_saving_anything(tmp_data):
    runner.init_db()
    with pytest.raises(RuntimeError, match=r"backend/\.env"):
        runner.run_all(sleep=no_sleep)
    assert rows() == []


def test_cli_without_key_exits_before_clearing_failures(tmp_data):
    runner.init_db()
    runner._save("r01", "flash", "gemini-3.5-flash", "failed", "timeout", None, {}, None)
    with pytest.raises(SystemExit) as exit_info:
        runner.main(["--retry-timeouts"])
    assert "backend/.env" in str(exit_info.value.code)
    assert len(rows()) == 1


def test_simultaneous_first_calls_share_one_client(monkeypatch):
    """Two uploads at once must not build two clients: the replaced one closes mid-request."""
    import gc
    import threading
    import time
    from google import genai

    class Conn:
        closed = False

    class Models:
        def __init__(self, conn):
            self.conn = conn

        def generate_content(self, **kw):
            time.sleep(0.1)
            gc.collect()
            if self.conn.closed:
                raise RuntimeError("Cannot send a request, as the client has been closed.")
            return type("R", (), {"text": "{}"})()

    class FakeClient:  # like genai.Client: slow to build, closes its connection when collected
        def __init__(self, **kw):
            time.sleep(0.05)
            self._conn = Conn()

        @property
        def models(self):
            return Models(self._conn)

        def __del__(self):
            self._conn.closed = True

    monkeypatch.setattr(genai, "Client", FakeClient)
    monkeypatch.setattr(runner, "_client", None)
    errors = []

    def call():
        try:
            runner.call_gemini("m", b"")
        except Exception as exc:
            errors.append(str(exc))

    threads = [threading.Thread(target=call) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
