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


def test_one_failure_is_recorded_and_run_continues(tmp_data):
    replies = iter([Exception("429 RESOURCE_EXHAUSTED"), "not json"])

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
    replies = iter([Exception("The read operation timed out"), Exception("429 RESOURCE_EXHAUSTED")])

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


def test_timeout_is_120_seconds():
    import config
    assert config.REQUEST_TIMEOUT_MS == 120_000


def test_reset(tmp_data):
    runner.run_all(call_model=lambda m, b: ANSWER, sleep=no_sleep)
    runner.reset()
    assert rows() == [] and runner.get_progress()["flash"]["done"] == 0
