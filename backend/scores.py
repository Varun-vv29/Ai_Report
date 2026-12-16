"""Spec 02: turn saved answers into scores, receipt details, a CSV and a recommendation.

Percentages count only receipts that have a row for that setup (an unfinished run
does not count not-yet-run receipts as wrong). Run: python scores.py
"""
import csv
import io
import json
import sys
from collections import Counter

import config
import runner
from marking import FIELDS, mark_receipt


def _pct(n: int, d: int) -> float | None:
    return round(100 * n / d, 1) if d else None


def _rows() -> dict[tuple[str, str], dict]:
    runner.init_db()
    con = runner.connect()
    try:
        return {(r["receipt_id"], r["setup"]): dict(r) for r in con.execute("SELECT * FROM results")}
    finally:
        con.close()


def _setup_summary(setup: dict, truths: list[dict], rows: dict) -> dict:
    marked = [(t, mark_receipt(t, rows[(t["id"], setup["id"])]), rows[(t["id"], setup["id"])])
              for t in truths if (t["id"], setup["id"]) in rows]
    done = len(marked)
    all_ok = [all(m[f]["correct"] for f in FIELDS) for _, m, _ in marked]
    latencies = [r["latency_ms"] for _, _, r in marked if r["status"] == "ok" and r["latency_ms"] is not None]
    by_tag = {}
    for tag in config.TAGS:
        hits = [ok for (t, _, _), ok in zip(marked, all_ok) if tag in t["tags"]]
        by_tag[tag] = _pct(sum(hits), len(hits))
    failures = [{"receipt_id": t["id"], "error": r["error"]} for t, _, r in marked if r["status"] == "failed"]
    return {
        "model": setup["model"],
        "done": done,
        "total": len(truths),
        "accuracy": {f: _pct(sum(m[f]["correct"] for _, m, _ in marked), done) for f in FIELDS},
        "all_correct": _pct(sum(all_ok), done),
        "failures": {"count": len(failures), "list": failures},
        "avg_latency_ms": round(sum(latencies) / len(latencies)) if latencies else None,
        "max_latency_ms": max(latencies) if latencies else None,
        "by_tag": by_tag,
        "answered_by": dict(Counter(r["model_used"] for _, _, r in marked if r["status"] == "ok")),
    }


def _name(setup_id: str) -> str:
    return setup_id.capitalize()


def _ms(value) -> str:
    return "n/a" if value is None else f"{value} ms"


def recommend(setups: dict) -> dict:
    if not setups or any(s["all_correct"] is None for s in setups.values()):
        return {"pick": None, "reason": "No results yet"}
    ranked = sorted(setups.items(), key=lambda kv: kv[1]["all_correct"], reverse=True)
    (best_id, best), (other_id, other) = ranked[0], ranked[1]
    gap = best["all_correct"] - other["all_correct"]
    speeds_known = best["avg_latency_ms"] is not None and other["avg_latency_ms"] is not None
    if gap < 5 and speeds_known and other["avg_latency_ms"] * 2 <= best["avg_latency_ms"]:
        return {"pick": other_id, "reason": (
            f"{_name(other_id)} is within {gap:.1f} points of {_name(best_id)} "
            f"({other['all_correct']:.1f}% vs {best['all_correct']:.1f}% fully right) and at least 2× faster "
            f"(avg {_ms(other['avg_latency_ms'])} vs {_ms(best['avg_latency_ms'])}).")}
    return {"pick": best_id, "reason": (
        f"{_name(best_id)} got {best['all_correct']:.1f}% fully right vs {other['all_correct']:.1f}% "
        f"for {_name(other_id)} (avg {_ms(best['avg_latency_ms'])} vs {_ms(other['avg_latency_ms'])}).")}


def get_summary() -> dict:
    truths, rows = runner.load_truth(), _rows()
    setups = {s["id"]: _setup_summary(s, truths, rows) for s in config.SETUPS}
    return {"setups": setups, "recommendation": recommend(setups)}


def get_receipt(receipt_id: str) -> dict:
    truth = next((t for t in runner.load_truth() if t["id"] == receipt_id), None)
    if truth is None:
        raise KeyError(receipt_id)
    rows = _rows()
    setups = {}
    for s in config.SETUPS:
        row = rows.get((receipt_id, s["id"]))
        setups[s["id"]] = {
            "status": row["status"] if row else None,
            "error": row["error"] if row else None,
            "raw_response": row["raw_response"] if row else None,
            "latency_ms": row["latency_ms"] if row else None,
            "model_used": row["model_used"] if row else None,
            "marks": mark_receipt(truth, row) if row else None,
        }
    return {"id": truth["id"], "tags": truth["tags"], "file": truth["file"],
            "truth": {f: truth[f] for f in FIELDS}, "setups": setups}


def list_receipts() -> list[dict]:
    rows = _rows()
    out = []
    for t in runner.load_truth():
        item = {"id": t["id"], "tags": t["tags"], "file": t["file"]}
        for s in config.SETUPS:
            row = rows.get((t["id"], s["id"]))
            item[f"{s['id']}_ok"] = all(m["correct"] for m in mark_receipt(t, row).values()) if row else None
        out.append(item)
    return out


def export_csv() -> str:
    rows = _rows()
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    header = ["receipt_id", "setup", "model_used", "status", "error", "latency_ms"]
    for f in FIELDS:
        header += [f"truth_{f}", f"ai_{f}", f"ok_{f}"]
    writer.writerow(header)
    for t in runner.load_truth():
        for s in config.SETUPS:
            row = rows.get((t["id"], s["id"]))
            if not row:
                continue
            marks = mark_receipt(t, row)
            line = [t["id"], s["id"], row["model_used"] or "", row["status"], row["error"] or "",
                    row["latency_ms"] or ""]
            for f in FIELDS:
                line += [t[f], row[f] if row[f] is not None else "", "✓" if marks[f]["correct"] else "✗"]
            writer.writerow(line)
    return buf.getvalue()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(get_summary(), indent=2, ensure_ascii=False))
