import sqlite3

import pytest

import config
import runner
import scores
from conftest import TMP_TRUTH

CORRECT = {t["id"]: {"shop": t["shop"], "date": t["date"], "tax": str(t["tax"]), "total": str(t["total"])}
           for t in TMP_TRUTH}


def add(receipt_id, setup, status="ok", error=None, latency_ms=1000, **vals):
    runner.init_db()
    con = sqlite3.connect(config.DB_FILE)
    primary = {s["id"]: s["model"] for s in config.SETUPS}[setup]
    con.execute("INSERT INTO results (receipt_id, setup, model_used, status, error, raw_response, shop, date,"
                " tax, total, latency_ms, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (receipt_id, setup, primary, status, error, str(vals) if vals else None, vals.get("shop"),
                 vals.get("date"), vals.get("tax"), vals.get("total"),
                 latency_ms if status == "ok" else None, "2026-12-16T00:00:00"))
    con.commit()
    con.close()


def test_empty_db_does_not_crash(tmp_data):
    s = scores.get_summary()
    assert s["setups"]["flash"]["done"] == 0 and s["setups"]["flash"]["all_correct"] is None
    assert s["setups"]["flash"]["avg_latency_ms"] is None
    assert s["recommendation"] == {"pick": None, "reason": "No results yet"}


def test_partial_run_scores_only_done_receipts(tmp_data):
    add("r01", "flash", **CORRECT["r01"])
    f = scores.get_summary()["setups"]["flash"]
    assert (f["done"], f["total"], f["all_correct"]) == (1, 3, 100.0)


def test_failures_count_wrong_and_listed(tmp_data):
    for r in ("r01", "r02"):
        add(r, "flash", **CORRECT[r])
    add("r03", "flash", status="failed", error="timeout")
    f = scores.get_summary()["setups"]["flash"]
    assert f["all_correct"] == 66.7
    assert f["failures"] == {"count": 1, "list": [{"receipt_id": "r03", "error": "timeout"}]}
    assert f["by_tag"]["noisy"] == 0.0 and f["by_tag"]["clean"] == 100.0
    assert f["accuracy"]["total"] == 66.7


def test_field_accuracy_and_latency(tmp_data):
    add("r01", "flash", latency_ms=1000, **CORRECT["r01"])
    add("r02", "flash", latency_ms=3000, **{**CORRECT["r02"], "tax": "999"})
    f = scores.get_summary()["setups"]["flash"]
    assert f["accuracy"] == {"shop": 100.0, "date": 100.0, "tax": 50.0, "total": 100.0}
    assert f["all_correct"] == 50.0
    assert (f["avg_latency_ms"], f["max_latency_ms"]) == (2000, 3000)


def test_recommendation_rules():
    a = {"all_correct": 90.0, "avg_latency_ms": 2000}
    b = {"all_correct": 70.0, "avg_latency_ms": 500}
    assert scores.recommend({"flash": a, "lite": b})["pick"] == "flash"
    b["all_correct"] = 87.0
    assert scores.recommend({"flash": a, "lite": b})["pick"] == "lite"
    b["avg_latency_ms"] = 1500
    assert scores.recommend({"flash": a, "lite": b})["pick"] == "flash"
    reason = scores.recommend({"flash": a, "lite": b})["reason"]
    assert "90.0%" in reason and "87.0%" in reason


def test_get_receipt_and_unknown(tmp_data):
    add("r01", "flash", **CORRECT["r01"])
    r = scores.get_receipt("r01")
    assert r["truth"]["total"] == 1134.0 and r["tags"] == ["clean"] and r["file"] == "r01.png"
    assert r["setups"]["flash"]["marks"]["total"]["correct"] and r["setups"]["lite"]["marks"] is None
    with pytest.raises(KeyError):
        scores.get_receipt("r99")


def test_list_receipts(tmp_data):
    add("r01", "flash", **CORRECT["r01"])
    add("r01", "lite", **{**CORRECT["r01"], "total": "1"})
    first = scores.list_receipts()[0]
    assert first == {"id": "r01", "tags": ["clean"], "file": "r01.png", "flash_ok": True, "lite_ok": False}
    assert scores.list_receipts()[1]["flash_ok"] is None


def test_answered_by_counts_backup_answers(tmp_data):
    add("r01", "flash", **CORRECT["r01"])
    add("r02", "flash", **CORRECT["r02"])
    con = sqlite3.connect(config.DB_FILE)
    con.execute("UPDATE results SET model_used = 'gemini-3.8-flash' WHERE receipt_id = 'r02'")
    con.commit()
    con.close()
    f = scores.get_summary()["setups"]["flash"]
    assert f["answered_by"] == {config.SETUPS[0]["model"]: 1, "gemini-3.8-flash": 1}
    assert f["all_correct"] == 100.0
    assert scores.get_receipt("r02")["setups"]["flash"]["model_used"] == "gemini-3.8-flash"


def test_export_csv(tmp_data):
    add("r01", "flash", **CORRECT["r01"])
    lines = scores.export_csv().splitlines()
    assert lines[0].startswith("receipt_id,setup,model_used,status,error,latency_ms,truth_shop,ai_shop,ok_shop")
    assert len(lines) == 2 and "✓" in lines[1]
