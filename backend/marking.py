"""Spec 02: fair marking. Each mark_* returns (correct, ai_clean, truth_clean, note)."""
import re
from difflib import SequenceMatcher

from dateutil import parser as dateparser

UNREADABLE = "could not read value"
SHOP_THRESHOLD = 0.85
AMOUNT_TOLERANCE = 0.01
FIELDS = ("shop", "date", "tax", "total")

MARKING_RULES = [
    "Amounts (tax, total): remove ₹, Rs, INR, /-, spaces and all commas, then compare as numbers; "
    "correct if they differ by at most 0.01. So '₹1,000.00' = '1000'.",
    "Dates: read day-first ('05/12/26' = 5 Dec 2026). Dates that start with a 4-digit year "
    "('2026-12-05', '2026.12.05') are read year-month-day. Compared as YYYY-MM-DD.",
    "Shop names: lowercase, '&' = 'and', punctuation and the words pvt / ltd / private / limited "
    "removed; correct if at least 85% similar (difflib ratio).",
    "A missing, empty or unreadable value is wrong. A failed call (timeout, bad JSON, rate limit) "
    "makes all four fields wrong.",
    "If a model is unavailable (quota, missing, overloaded or timeout), a backup model from the same "
    "family answers instead; that answer is scored for the setup and labelled with the model that gave it.",
]


def _note(raw, ai_clean, truth_clean, correct: bool, extra: str = "") -> str:
    return f"{raw} → {ai_clean} {'=' if correct else '≠'} {truth_clean} {'✓' if correct else '✗'}{extra}"


def _blank(ai) -> bool:
    return ai is None or str(ai).strip() == "" or str(ai).strip().lower() == "null"


def clean_amount(ai) -> float | None:
    if _blank(ai):
        return None
    text = re.sub(r"(?i)₹|rs|inr|/-|,|\s", "", str(ai)).lstrip(".")
    try:
        return float(text)
    except ValueError:
        return None


def mark_amount(ai, truth: float):
    truth_clean = float(truth)
    value = clean_amount(ai)
    if value is None:
        return False, None, truth_clean, UNREADABLE
    correct = abs(value - truth_clean) <= AMOUNT_TOLERANCE
    return correct, value, truth_clean, _note(ai, f"{value:.2f}", f"{truth_clean:.2f}", correct)


def clean_date(ai) -> str | None:
    if _blank(ai):
        return None
    text = str(ai).strip()
    year_first = re.match(r"^\d{4}[-./ ]", text) is not None
    try:
        parsed = dateparser.parse(text, yearfirst=year_first, dayfirst=not year_first)
    except (ValueError, OverflowError):
        return None
    return parsed.date().isoformat()


def mark_date(ai, truth: str):
    value = clean_date(ai)
    if value is None:
        return False, None, truth, UNREADABLE
    correct = value == truth
    return correct, value, truth, _note(ai, value, truth, correct)


def normalize_shop(name: str) -> str:
    text = str(name).lower().replace("&", " and ")
    text = re.sub(r"[^\w\s]", " ", text)
    words = [w for w in text.split() if w not in {"pvt", "ltd", "private", "limited"}]
    return " ".join(words)


def mark_shop(ai, truth: str):
    truth_clean = normalize_shop(truth)
    if _blank(ai) or not normalize_shop(ai):
        return False, None, truth_clean, UNREADABLE
    value = normalize_shop(ai)
    ratio = SequenceMatcher(None, value, truth_clean).ratio()
    correct = ratio >= SHOP_THRESHOLD
    return correct, value, truth_clean, _note(ai, value, truth_clean, correct, f" ({ratio:.0%} similar)")


def mark_receipt(truth: dict, row) -> dict[str, dict]:
    if row["status"] == "failed":
        note = row["error"] or "failed"
        return {f: {"correct": False, "ai_clean": None, "truth_clean": truth[f], "note": note} for f in FIELDS}
    markers = {"shop": mark_shop, "date": mark_date, "tax": mark_amount, "total": mark_amount}
    out = {}
    for field, marker in markers.items():
        correct, ai_clean, truth_clean, note = marker(row[field], truth[field])
        out[field] = {"correct": correct, "ai_clean": ai_clean, "truth_clean": truth_clean, "note": note}
    return out
