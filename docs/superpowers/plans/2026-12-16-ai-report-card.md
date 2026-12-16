# AI Report Card Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Two Gemini setups sit the same 20-receipt exam; a fair marker grades them and a one-page web app shows the results and a recommendation.

**Architecture:** A Python backend generates receipts (Pillow, seed 42), runs each model once per receipt with every answer saved to SQLite right away (that's how resume works), marks the answers with pure functions, and exposes everything through FastAPI. A React + Vite + Tailwind page reads the API. Every backend module imports `config` and reads `config.X` *at call time*, so tests can monkeypatch paths.

**Tech Stack:** Python 3.13 (spec floor 3.11), Pillow, python-dateutil, google-genai, SQLite, FastAPI + uvicorn, pytest + httpx; React + Vite + Tailwind v4 (`@tailwindcss/vite`), vitest.

**Spec:** `docs/superpowers/specs/2026-12-16-ai-report-card-design.md` (wins on conflict) on top of `docs/specs/PLAN.md`, `01_RECEIPTS.md`, `02_RUNNER_MARKING.md`, `03_API.md`, `04_FRONTEND.md`, `README.md` (copied into the repo in Task 1).

## Global Constraints

- Shared answer shape, verbatim: `{ "shop": str, "date": "YYYY-MM-DD", "tax": float, "total": float }`; truth adds `id`, `file`, `tags`.
- `SEED = 42`; same receipts every run.
- 20 receipts, one tag each, 5 per tag: r01–r05 `clean`, r06–r10 `indian_commas`, r11–r15 `split_tax`, r16–r20 `noisy`.
- Setup ids `flash` and `lite`; colours everywhere: flash = indigo, lite = amber.
- PROMPT copied verbatim from `docs/specs/PLAN.md`; `temperature=0`, `response_mime_type="application/json"`; `SLEEP_SECONDS = 5`.
- `GEMINI_API_KEY` only from the environment; never in code, never committed.
- `backend/data/results.db`, receipts and `truth.json` ARE committed (the live site shows saved results). `.venv/`, `node_modules/`, `.env`, `__pycache__/`, `frontend/dist/` are ignored.
- Commands assume Git Bash from the repo root `C:/Users/Varun/OneDrive/Desktop/ai-report-card`; Python is `.venv/Scripts/python`.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. **AI gives amounts as JSON numbers or with `Rs.` / `INR` / `₹` and commas** (`1134`, `"Rs. 1,134.00"`): marked correct. Test in Task 2.
2. **AI gives dates year-first** (`2026-12-05`, `2026.12.05`): marked correct, not read as 12 May. Test in Task 2.
3. **The model's JSON is wrapped in a one-item list, has extra keys, or is missing keys**: the dict is used, and missing keys become null (field wrong, but no crash and no `bad_json`). Test in Task 3.
4. **Page opened before any run (empty DB)**: the summary returns zero counts and `None` for percentages, and the page shows "No results yet". Tests in Tasks 4 and 5; manual check in Task 6.
5. **Run interrupted part-way (27/40)**: the summary scores only receipts that have a row and reports `done`/`total`, so receipts that haven't run yet aren't counted as wrong. Test in Task 4.

---

### Task 1: Project skeleton + receipt generator (spec 01)

**Files:**
- Create: `.gitignore`, `backend/requirements.txt`, `backend/config.py`, `backend/make_receipts.py`, `backend/tests/test_receipts.py`, `docs/specs/*` (copy of the six files from `C:/Users/Varun/OneDrive/Desktop/ai-report-card-specs/`)
- Output: `backend/data/receipts/r01.png … r20.png`, `backend/data/truth.json`

**Interfaces:**
- Produces (config): `SEED = 42`, `BACKEND_DIR`, `DATA_DIR`, `RECEIPTS_DIR`, `TRUTH_FILE`, `DB_FILE` (`pathlib.Path`, under `backend/data/`), `TAGS = ["clean", "indian_commas", "split_tax", "noisy"]`, `FONT_CANDIDATES = ["DejaVuSansMono.ttf", "C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/CascadiaMono.ttf", "C:/Windows/Fonts/cour.ttf"]`.
- Produces (make_receipts):
  - `indian_format(amount: float) -> str`: lakh grouping, 2 decimals, no `₹`.
  - `pick_font(size: int = 18) -> ImageFont.FreeTypeFont`: the first candidate that loads and draws `₹` (its glyph mask differs from the mask of `"\U000F0000"`). Raises `RuntimeError` if none does. Never `load_default`.
  - `build_receipt(n: int, tag: str) -> tuple[list[str], dict]`: printed lines plus truth entry (`id` = `f"r{n:02d}"`, `file`, `shop`, `date` ISO, `tax`, `total`, `tags=[tag]`). Uses module `random`.
  - `parse_printed(lines: list[str]) -> dict`: reads back `shop`, `date` (ISO), `subtotal`, `discount` (0.0 if absent), `tax` (sum of all tax lines), `total`.
  - `generate_all() -> list[tuple[list[str], dict]]`: calls `random.seed(SEED)` first, then builds n = 1..20 with the tag layout from Global Constraints.
  - `render(lines: list[str], noisy: bool) -> PIL.Image.Image`
  - `main(receipts_dir: Path | None = None, truth_file: Path | None = None) -> list[dict]`: defaults to config paths; writes the PNGs and `truth.json` (indent 2), runs the self-check (`parse_printed` agrees with truth, 5 per tag, 20 total) and raises `AssertionError` on a mismatch.
- Printed line labels (fixed, so `parse_printed` can find them): line 0 = shop name; `Date: <formatted>`; `Subtotal`; one tax line `GST 5%` / `GST 18%`, or two lines `CGST 9%` + `SGST 9%` / `CGST 2.5%` + `SGST 2.5%`; `Discount` (non-clean only, some receipts); `Grand Total`; last line `Thank you`. Amounts are right-aligned so lines fit 420 px (≈38 chars at 18 px Consolas). `indian_commas` receipts print every amount as `₹` + `indian_format`; all others print plain `1134.00`.
- Date formats: clean → `05/12/2026`. Non-clean receipts cycle through `05/12/26`, `5-Dec-2026`, `2026.12.05`, `05 DEC 2026` so that each appears at least once. All dates fall between 2026-01-01 and 2026-12-15.

- [ ] **Step 1: Set up the repo and environment**

Copy the six spec files into `docs/specs/`. Write `.gitignore` per Global Constraints. Write `backend/requirements.txt`: `pillow`, `python-dateutil`, `google-genai`, `fastapi`, `uvicorn`, `httpx`, `pytest`. Then:
Run: `python -m venv .venv && .venv/Scripts/python -m pip install -r backend/requirements.txt`
Expected: installs without errors.

- [ ] **Step 2: Write failing tests in `backend/tests/test_receipts.py`**

```python
from collections import Counter
from datetime import date
import re
import make_receipts as mr

def test_indian_format():
    assert mr.indian_format(123456.0) == "1,23,456.00"
    assert mr.indian_format(1000) == "1,000.00"
    assert mr.indian_format(999.5) == "999.50"
    assert mr.indian_format(10000) == "10,000.00"
    assert mr.indian_format(200000) == "2,00,000.00"
    assert mr.indian_format(1234567.0) == "12,34,567.00"

def test_font_is_monospace_and_draws_rupee():
    f = mr.pick_font()
    assert bytes(f.getmask("\u20b9")) != bytes(f.getmask("\U000F0000"))
    assert f.getlength("i") == f.getlength("W")

def test_twenty_receipts_one_tag_each_five_per_tag():
    items = mr.generate_all()
    assert [t["id"] for _, t in items] == [f"r{n:02d}" for n in range(1, 21)]
    assert all(len(t["tags"]) == 1 for _, t in items)
    assert Counter(t["tags"][0] for _, t in items) == {"clean": 5, "indian_commas": 5, "split_tax": 5, "noisy": 5}

def test_truth_matches_printed_lines():
    for lines, t in mr.generate_all():
        p = mr.parse_printed(lines)
        assert (p["shop"], p["date"], p["tax"], p["total"]) == (t["shop"], t["date"], t["tax"], t["total"])
        assert t["total"] == round(p["subtotal"] - p["discount"] + p["tax"], 2)

def test_clean_is_strict_baseline():
    for lines, t in mr.generate_all():
        if t["tags"] == ["clean"]:
            text = "\n".join(lines)
            assert "Discount" not in text and "\u20b9" not in text
            assert re.search(r"Date: \d{2}/\d{2}/\d{4}$", text, re.M)

def test_indian_commas_range_and_format():
    for lines, t in mr.generate_all():
        if t["tags"] == ["indian_commas"]:
            assert 10000 <= t["total"] <= 200000
            assert any("Grand Total" in l and "\u20b9" + mr.indian_format(t["total"]) in l for l in lines)

def test_split_tax_two_equal_half_rate_lines():
    for lines, t in mr.generate_all():
        if t["tags"] == ["split_tax"]:
            c = [l for l in lines if l.startswith("CGST")]; s = [l for l in lines if l.startswith("SGST")]
            assert len(c) == len(s) == 1
            assert c[0].split()[1] == s[0].split()[1] in ("9%", "2.5%")

def test_dates_in_range_and_all_formats_used():
    items = mr.generate_all()
    for _, t in items:
        assert date(2026, 1, 1) <= date.fromisoformat(t["date"]) <= date(2026, 12, 15)
    date_lines = [l for lines, t in items if t["tags"] != ["clean"] for l in lines if l.startswith("Date:")]
    for pat in [r"\d{2}/\d{2}/\d{2}$", r"\d{1,2}-[A-Z][a-z]{2}-\d{4}$", r"\d{4}\.\d{2}\.\d{2}$", r"\d{2} [A-Z]{3} \d{4}$"]:
        assert any(re.search(pat, l) for l in date_lines), pat

def test_some_discounts_on_non_clean():
    with_discount = [t for lines, t in mr.generate_all() if any(l.startswith("Discount") for l in lines)]
    assert len(with_discount) >= 3

def test_main_writes_files_and_is_reproducible(tmp_path):
    a = mr.main(tmp_path / "a", tmp_path / "a.json")
    b = mr.main(tmp_path / "b", tmp_path / "b.json")
    assert a == b and len(a) == 20
    assert (tmp_path / "a" / "r20.png").read_bytes() == (tmp_path / "b" / "r20.png").read_bytes()
```

- [ ] **Step 3: Run the tests to confirm they fail**

Run: `cd backend && ../.venv/Scripts/python -m pytest tests/test_receipts.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'make_receipts'`.

- [ ] **Step 4: Implement `backend/config.py` and `backend/make_receipts.py` per the Interfaces above**

Round every amount to 2 decimals *before* printing it, and compute truth from those rounded numbers. For split tax, round CGST and SGST separately. For `indian_commas`, scale item prices so the total lands in 10,000–2,00,000 (resample if it misses). `noisy`: `rotate(angle 2–5°, expand=True, fillcolor="white")`, then `GaussianBlur(0.6–1.0)`, then 30–60 grey 1–2 px specks. About 15 shop names, including `Sharma General Store`, `A1 Medicals`, `Krishna Bakery & Sweets` and `FreshMart Pvt Ltd`. `if __name__ == "__main__": main()`.

- [ ] **Step 5: Run the tests to confirm they pass**

Run: `cd backend && ../.venv/Scripts/python -m pytest tests/test_receipts.py -v`
Expected: 10 passed.

- [ ] **Step 6: Generate the real receipts and inspect them**

Run: `cd backend && ../.venv/Scripts/python make_receipts.py`
Expected: no AssertionError; 20 PNGs and `truth.json` (20 entries).
Then open `r01.png`, `r06.png`, `r11.png` and `r16.png` (one per tag) with the Read tool. Check that `₹` is a real symbol (not a box), no text is clipped at 420 px, and the noisy receipt is rotated with a white background.

- [ ] **Step 7: Commit**

```bash
git add .gitignore docs/specs backend/requirements.txt backend/config.py backend/make_receipts.py backend/tests/test_receipts.py backend/data/receipts backend/data/truth.json
git commit -m "Add receipt generator, answer key and 20 receipts"
```

---

### Task 2: Fair marking (spec 02, `marking.py`)

**Files:**
- Create: `backend/marking.py`, `backend/tests/test_marking.py`

**Interfaces:**
- Produces: every `mark_*` returns `tuple[bool, object | None, object, str]` = `(correct, ai_clean, truth_clean, note)`. `ai` may be `None`, a `str`, an `int` or a `float`.
  - `mark_amount(ai, truth: float)`: strip `₹`, `Rs`, `INR`, spaces, commas and leading dots → `float`; correct if `abs(diff) <= 0.01`.
  - `mark_date(ai, truth: str)`: if the cleaned text matches `^\d{4}[-./ ]`, parse with `yearfirst=True, dayfirst=False`; otherwise `dayfirst=True`; result is `YYYY-MM-DD`.
  - `mark_shop(ai, truth: str)`: lowercase, `&` → `and`, remove punctuation and the words `pvt ltd private limited`, collapse spaces; correct if `SequenceMatcher` ratio ≥ 0.85.
  - Unparseable / None / empty → `(False, None, truth_clean, "could not read value")`.
  - Note format, e.g. `"₹1,00,000.00 → 100000.00 = 100000.00 ✓"`, with `≠` and `✗` when wrong.
  - `mark_receipt(truth: dict, row: dict) -> dict[str, dict]`: keys `shop date tax total`, each `{"correct", "ai_clean", "truth_clean", "note"}`. If `row["status"] == "failed"`, all four are wrong with `note = row["error"]`.
  - `MARKING_RULES: list[str]`: plain-English rules for `/config`.

- [ ] **Step 1: Write failing tests**

```python
import marking as m

def test_amounts():
    assert m.mark_amount("₹1,00,000.00", 100000.0)[0]
    assert m.mark_amount("Rs. 1,134.00", 1134.0)[0]
    assert m.mark_amount("INR 1134", 1134.0)[0]
    assert m.mark_amount(1134, 1134.0)[0]
    assert m.mark_amount(54.004, 54.0)[0]
    assert not m.mark_amount("1135.00", 1134.0)[0]
    assert m.mark_amount(None, 54.0) == (False, None, 54.0, "could not read value")
    assert m.mark_amount("abc", 54.0)[3] == "could not read value"

def test_dates_day_first_and_year_first():
    for s in ["05/12/2026", "05/12/26", "5-Dec-2026", "2026.12.05", "05 DEC 2026", "2026-12-05"]:
        assert m.mark_date(s, "2026-12-05")[:2] == (True, "2026-12-05"), s
    assert not m.mark_date("12/05/2026", "2026-12-05")[0]
    assert m.mark_date("", "2026-12-05")[3] == "could not read value"

def test_shops():
    assert m.mark_shop("SHARMA GENERAL STORE", "Sharma General Store")[0]
    assert m.mark_shop("FreshMart", "FreshMart Pvt Ltd")[0]
    assert m.mark_shop("Krishna Bakery and Sweets", "Krishna Bakery & Sweets")[0]
    assert not m.mark_shop("A1 Medicals", "Sharma General Store")[0]
    assert not m.mark_shop(None, "A1 Medicals")[0]

def test_note_shows_how_it_was_marked():
    assert m.mark_amount("₹1,00,000.00", 100000.0)[3] == "₹1,00,000.00 → 100000.00 = 100000.00 ✓"

def test_mark_receipt_ok_and_failed():
    truth = {"shop": "A1 Medicals", "date": "2026-12-05", "tax": 54.0, "total": 1134.0}
    ok = {"status": "ok", "error": None, "shop": "A1 Medicals", "date": "05/12/2026", "tax": "54", "total": "1,134.00"}
    assert all(v["correct"] for v in m.mark_receipt(truth, ok).values())
    failed = {"status": "failed", "error": "rate_limit", "shop": None, "date": None, "tax": None, "total": None}
    res = m.mark_receipt(truth, failed)
    assert set(res) == {"shop", "date", "tax", "total"}
    assert all(not v["correct"] and v["note"] == "rate_limit" for v in res.values())
```

- [ ] **Step 2: Run the tests to confirm they fail**

Run: `cd backend && ../.venv/Scripts/python -m pytest tests/test_marking.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'marking'`.

- [ ] **Step 3: Implement `backend/marking.py` per the Interfaces above**

- [ ] **Step 4: Run the tests to confirm they pass**

Run: `cd backend && ../.venv/Scripts/python -m pytest tests/test_marking.py -v`
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add backend/marking.py backend/tests/test_marking.py
git commit -m "Add fair marking with year-first date handling"
```

---

### Task 3: Runner with resume (spec 02, `runner.py` + config setups)

**Files:**
- Modify: `backend/config.py` (add `SETUPS`, `PROMPT`, `SLEEP_SECONDS = 5`)
- Create: `backend/runner.py`, `backend/tests/test_runner.py`, `backend/tests/conftest.py`

**Interfaces:**
- Consumes: `config.TRUTH_FILE`, `config.RECEIPTS_DIR`, `config.DB_FILE`; `truth.json` entries from Task 1.
- Produces:
  - `SETUPS = [{"id": "flash", "model": <current Flash id>}, {"id": "lite", "model": <current Flash-Lite id>}]`
  - `init_db() -> None`: creates the `results` table, verbatim from spec 02.
  - `call_gemini(model: str, img_bytes: bytes) -> str`: the spec-02 call; returns `resp.text`.
  - `parse_answer(text: str) -> dict`: `json.loads`; a one-item list holding a dict is unwrapped; anything that isn't a dict raises `ValueError("bad_json")`; returns exactly the keys `shop date tax total`, each value `str` or `None`.
  - `classify_error(exc: Exception) -> str`: `"rate_limit"` if `"429"` or `RESOURCE_EXHAUSTED` is in `str(exc)`; `"bad_json"` for `json.JSONDecodeError` or `ValueError("bad_json")`; `"timeout"` for `TimeoutError` or `"timeout"`/`"deadline"` in the lowercased message; otherwise `str(exc)[:200]`.
  - `run_all(progress_callback=None, call_model=call_gemini, sleep=time.sleep) -> None`: skips (receipt_id, setup) pairs that already have a row; wraps each call + parse in `try/except Exception` (not `BaseException`: Ctrl+C must stop the run, not become a failed row); inserts and commits one row right after each call; `latency_ms` is measured around `call_model`; `sleep(config.SLEEP_SECONDS)` after each call; `progress_callback(get_progress())` after each insert.
  - `get_progress() -> dict[str, dict]`, e.g. `{"flash": {"done": 12, "total": 20}, "lite": {...}}`.
  - `reset() -> None`: deletes all rows.
- `conftest.py` fixture `tmp_data(tmp_path, monkeypatch)`: writes a 3-receipt `truth.json` plus tiny PNGs into tmp_path, monkeypatches `config.TRUTH_FILE/RECEIPTS_DIR/DB_FILE`, and returns the path. Task 4 and Task 5 reuse it.

- [ ] **Step 1: Look up the current model ids**

Run: `.venv/Scripts/python -c "from google import genai; [print(m.name) for m in genai.Client().models.list() if 'flash' in m.name]"`
Expected: a list of model names. Pick the newest stable Flash and Flash-Lite ids. If `GEMINI_API_KEY` isn't set, stop and ask the user to set it (`! export GEMINI_API_KEY=...`).

- [ ] **Step 2: Write failing tests (all with a fake `call_model` and `sleep=lambda s: None`)**

```python
import json, sqlite3, pytest, config, runner

ANSWER = json.dumps({"shop": "A1 Medicals", "date": "05/12/2026", "tax": 54, "total": 1134})

def rows():
    return sqlite3.connect(config.DB_FILE).execute("SELECT receipt_id, setup, status, error, tax FROM results").fetchall()

def test_runs_every_pair_and_stores_strings(tmp_data):
    runner.run_all(call_model=lambda m, b: ANSWER, sleep=lambda s: None)
    assert len(rows()) == 6 and all(r[2] == "ok" and r[4] == "54" for r in rows())
    assert runner.get_progress() == {"flash": {"done": 3, "total": 3}, "lite": {"done": 3, "total": 3}}

def test_resume_does_not_repeat(tmp_data):
    calls = []
    def flaky(m, b):
        if len(calls) == 4: raise KeyboardInterrupt
        calls.append(m); return ANSWER
    with pytest.raises(KeyboardInterrupt):
        runner.run_all(call_model=flaky, sleep=lambda s: None)
    assert len(rows()) == 4
    later = []
    runner.run_all(call_model=lambda m, b: later.append(m) or ANSWER, sleep=lambda s: None)
    assert len(later) == 2 and len(rows()) == 6

def test_one_failure_is_recorded_and_run_continues(tmp_data):
    replies = iter([Exception("429 RESOURCE_EXHAUSTED"), "not json"])
    def model(m, b):
        r = next(replies, ANSWER)
        if isinstance(r, Exception): raise r
        return r
    runner.run_all(call_model=model, sleep=lambda s: None)
    errors = sorted(r[3] for r in rows() if r[2] == "failed")
    assert errors == ["bad_json", "rate_limit"] and len(rows()) == 6

def test_parse_answer_tolerates_list_extra_and_missing_keys():
    assert runner.parse_answer('[{"shop": "X", "total": 5, "extra": 1}]') == {"shop": "X", "date": None, "tax": None, "total": "5"}
    with pytest.raises(ValueError): runner.parse_answer('"just a string"')

def test_classify_error():
    assert runner.classify_error(TimeoutError()) == "timeout"
    assert runner.classify_error(Exception("Deadline exceeded")) == "timeout"
    assert runner.classify_error(json.JSONDecodeError("x", "", 0)) == "bad_json"

def test_reset(tmp_data):
    runner.run_all(call_model=lambda m, b: ANSWER, sleep=lambda s: None)
    runner.reset()
    assert rows() == [] and runner.get_progress()["flash"]["done"] == 0
```

- [ ] **Step 3: Run the tests to confirm they fail**

Run: `cd backend && ../.venv/Scripts/python -m pytest tests/test_runner.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'runner'`.

- [ ] **Step 4: Implement `config.py` additions and `backend/runner.py` per the Interfaces above**

Copy PROMPT verbatim from `docs/specs/PLAN.md`. `python runner.py` calls `run_all(progress_callback=print)`.

- [ ] **Step 5: Run the tests to confirm they pass**

Run: `cd backend && ../.venv/Scripts/python -m pytest tests -v`
Expected: all tests pass (Tasks 1–3).

- [ ] **Step 6: Commit**

```bash
git add backend/config.py backend/runner.py backend/tests/test_runner.py backend/tests/conftest.py
git commit -m "Add runner with per-call saving, failure capture and resume"
```

- [ ] **Step 7: Live resume check (uses 40 free-tier calls)**

Run: `cd backend && ../.venv/Scripts/python runner.py`, press Ctrl+C after about 10 progress lines, then run it again.
Expected: the second run starts from where the first stopped, and `sqlite3 data/results.db "select count(*) from results"` ends at 40. Don't commit `results.db` yet (Task 7 does that).

---

### Task 4: Scores, receipt detail, CSV, recommendation (spec 02, `scores.py`)

**Files:**
- Create: `backend/scores.py`, `backend/tests/test_scores.py`

**Interfaces:**
- Consumes: `marking.mark_receipt`, `runner.init_db`, `config.SETUPS`, the `tmp_data` fixture.
- Produces:
  - `get_summary() -> dict`, shaped `{"setups": {id: S}, "recommendation": {"pick": id | None, "reason": str}}`, where `S` = `{"model", "done", "total", "accuracy": {"shop","date","tax","total": float | None}, "all_correct": float | None, "failures": {"count": int, "list": [{"receipt_id", "error"}]}, "avg_latency_ms": int | None, "max_latency_ms": int | None, "by_tag": {tag: float | None}}`. Percentages are rounded to 1 decimal over the receipts *that have a row* for that setup (`done`); `None` when `done == 0`. Latency counts `ok` rows only.
  - `recommend(setups: dict) -> dict`: pick the higher `all_correct`; if the gap is < 5 points and the other setup's `avg_latency_ms` is ≤ half, pick the faster one. If any `all_correct` is `None`, return `{"pick": None, "reason": "No results yet"}`. Otherwise the reason quotes the numbers, e.g. `"Flash got 85.0% fully right vs 60.0% for Lite (avg 2100 ms vs 900 ms)."`
  - `get_receipt(receipt_id: str) -> dict`: `{"id", "tags", "file", "truth": {shop,date,tax,total}, "setups": {id: {"status", "error", "raw_response", "latency_ms", "marks": <mark_receipt output> | None}}}`. `marks` is `None` when there's no row yet. Raises `KeyError` for an unknown id.
  - `list_receipts() -> list[dict]`: `[{"id", "tags", "flash_ok": bool | None, "lite_ok": bool | None}]` (ok = all 4 correct; `None` = not run yet).
  - `export_csv() -> str`: header `receipt_id,setup,status,error,latency_ms,` + for each field `f`: `truth_f,ai_f,ok_f`; ok values are `✓`/`✗`.

- [ ] **Step 1: Write failing tests**

Seed rows by inserting into `results` directly (test helper `add(receipt_id, setup, status="ok", error=None, latency_ms=1000, **vals)`). The `tmp_data` receipts are r01 `clean`, r02 `split_tax`, r03 `noisy`. The test-file constant `CORRECT[rid]` holds that receipt's tmp truth `shop/date/tax/total` as strings (date in ISO).

```python
def test_empty_db_does_not_crash(tmp_data):
    s = scores.get_summary()
    assert s["setups"]["flash"]["done"] == 0 and s["setups"]["flash"]["all_correct"] is None
    assert s["recommendation"] == {"pick": None, "reason": "No results yet"}

def test_partial_run_scores_only_done_receipts(tmp_data):
    add("r01", "flash", **CORRECT["r01"])           # 1 of 3 done, fully right
    f = scores.get_summary()["setups"]["flash"]
    assert (f["done"], f["total"], f["all_correct"]) == (1, 3, 100.0)

def test_failures_count_wrong_and_listed(tmp_data):
    for r in ("r01", "r02"): add(r, "flash", **CORRECT[r])
    add("r03", "flash", status="failed", error="timeout")
    f = scores.get_summary()["setups"]["flash"]
    assert f["all_correct"] == 66.7 and f["failures"] == {"count": 1, "list": [{"receipt_id": "r03", "error": "timeout"}]}
    assert f["by_tag"]["noisy"] == 0.0 and f["by_tag"]["clean"] == 100.0

def test_recommendation_rules():
    a = {"all_correct": 90.0, "avg_latency_ms": 2000}; b = {"all_correct": 70.0, "avg_latency_ms": 500}
    assert scores.recommend({"flash": a, "lite": b})["pick"] == "flash"
    b["all_correct"] = 87.0
    assert scores.recommend({"flash": a, "lite": b})["pick"] == "lite"     # gap 3 < 5 and ≥2× faster
    b["avg_latency_ms"] = 1500
    assert scores.recommend({"flash": a, "lite": b})["pick"] == "flash"    # not 2× faster

def test_get_receipt_and_unknown(tmp_data):
    add("r01", "flash", **CORRECT["r01"])
    r = scores.get_receipt("r01")
    assert r["setups"]["flash"]["marks"]["total"]["correct"] and r["setups"]["lite"]["marks"] is None
    with pytest.raises(KeyError): scores.get_receipt("r99")

def test_export_csv(tmp_data):
    add("r01", "flash", **CORRECT["r01"])
    lines = scores.export_csv().splitlines()
    assert lines[0].startswith("receipt_id,setup,status,error,latency_ms,truth_shop,ai_shop,ok_shop")
    assert len(lines) == 2 and "✓" in lines[1]
```

- [ ] **Step 2: Run the tests to confirm they fail**

Run: `cd backend && ../.venv/Scripts/python -m pytest tests/test_scores.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scores'`.

- [ ] **Step 3: Implement `backend/scores.py` per the Interfaces above**

`python scores.py` pretty-prints `get_summary()`.

- [ ] **Step 4: Run the tests to confirm they pass, then check against real data**

Run: `cd backend && ../.venv/Scripts/python -m pytest tests -v && ../.venv/Scripts/python scores.py`
Expected: all pass; the summary for the live run from Task 3 shows 20/20 done per setup and plausible percentages.

- [ ] **Step 5: Commit**

```bash
git add backend/scores.py backend/tests/test_scores.py
git commit -m "Add scoring, receipt detail, CSV export and recommendation"
```

---

### Task 5: FastAPI backend (spec 03)

**Files:**
- Create: `backend/api.py`, `backend/tests/test_api.py`

**Interfaces:**
- Consumes: `runner.run_all/get_progress/reset/init_db`, `scores.*`, `marking.MARKING_RULES`, `config.SETUPS/PROMPT/RECEIPTS_DIR`.
- Produces the endpoints from spec 03 exactly, plus:
  - A run lock: `/run` starts `runner.run_all` in a daemon thread; `running` is cleared in a `finally`. A second `/run` while running returns `{"started": false, "reason": "already running"}`.
  - `POST /reset` while running returns HTTP 409 `{"detail": "test is running"}`; otherwise `{"reset": true}`.
  - `GET /receipt/{id}` returns 404 for an unknown id and adds `image_url = f"/receipts/{file}"`.
  - `GET /progress` = `{"running": bool, **runner.get_progress()}`.
  - `GET /config` = `{"setups": SETUPS, "prompt": PROMPT, "marking_rules": MARKING_RULES, "repo_url": <GitHub URL or "">}`.
  - `GET /export.csv` with `media_type="text/csv"` and `Content-Disposition: attachment; filename=results.csv`.
  - CORS allows all origins; `/receipts` mounts `config.RECEIPTS_DIR` as static files; `init_db()` runs on startup.

- [ ] **Step 1: Write failing tests with `fastapi.testclient.TestClient` and the `tmp_data` fixture**

Tests: `test_summary_and_list_on_empty_db` (200, `pick` is None, 3 receipts all `flash_ok` None); `test_run_twice_is_refused_and_reset_blocked_while_running` (monkeypatch `runner.run_all` with a fake that blocks on a `threading.Event`; first `/run` → `started: true`, second → `started: false`, `/reset` → 409; set the event, wait until `/progress` shows `running: false`, then `/reset` → 200); `test_receipt_detail_and_404` (`/receipt/r01` has `image_url == "/receipts/r01.png"`, and GET on that URL returns 200 `image/png`; `/receipt/r99` → 404); `test_config_exposes_prompt_and_rules`; `test_export_csv_headers` (`content-type` starts with `text/csv`).
Note: the app must read `config.RECEIPTS_DIR` when it is created. Build it in `create_app()` and set `app = create_app()`; tests call `create_app()` after monkeypatching.

- [ ] **Step 2: Run the tests to confirm they fail**

Run: `cd backend && ../.venv/Scripts/python -m pytest tests/test_api.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'api'`.

- [ ] **Step 3: Implement `backend/api.py` per the Interfaces above**

- [ ] **Step 4: Run the tests to confirm they pass**

Run: `cd backend && ../.venv/Scripts/python -m pytest tests -v`
Expected: all pass.

- [ ] **Step 5: Manual check of the spec-03 "Done when"**

Run: `cd backend && ../.venv/Scripts/python -m uvicorn api:app --port 8000`. Open `/docs`; every GET returns data. Then: `POST /reset`, `POST /run`, kill uvicorn after a few calls, restart it, `POST /run` again. `/progress` should continue from the saved count. Let the run finish so 40 rows exist.

- [ ] **Step 6: Commit**

```bash
git add backend/api.py backend/tests/test_api.py
git commit -m "Add FastAPI backend with background run and resume"
```

---

### Task 6: React page (spec 04)

**Files:**
- Create: `frontend/` (Vite React template + `@tailwindcss/vite`), `frontend/src/lib.js`, `frontend/src/lib.test.js`, `frontend/src/api.js`, `frontend/src/App.jsx`, `frontend/src/components/{Header,Progress,Scoreboard,ByTag,Recommendation,ReceiptGrid,ReceiptViewer,Transparency}.jsx`

**Interfaces:**
- Consumes: the Task 5 endpoints; `VITE_API_URL` (default `http://localhost:8000`).
- Produces:
  - `lib.js`: `SETUP_COLORS = {flash: "indigo", lite: "amber"}`; `pctColor(p: number | null) -> "green" | "amber" | "red" | "zinc"` (≥80 / 50–79 / <50 / null); `fmtPct(p) -> string` (`"—"` for null); `fmtMs(ms) -> string` (`"1.2 s"`, `"—"` for null).
  - `api.js`: `get(path)`, `post(path)` that throw on network or non-2xx errors, plus `API_URL`.
- Look and sections exactly as in spec 04 (dark zinc, rounded-2xl, Inter, ✓/✗ badges). Since Tailwind builds class names from the source, keep a literal class map per colour (for example `bg-indigo-500`) instead of building names like `` `bg-${c}-500` ``.
- States: if the backend is unreachable, show a red banner with "Can't reach the API at <API_URL>" and a Retry button. If there are no results (`pick === null`), the scoreboard shows "No results yet — press Run test". While running, poll `/progress` every 2 s, then reload the summary and receipt list when it finishes.

- [ ] **Step 1: Scaffold the app**

Run: `npm create vite@latest frontend -- --template react && cd frontend && npm install && npm install -D tailwindcss @tailwindcss/vite vitest`
Add the Tailwind plugin to `vite.config.js`, `@import "tailwindcss";` to `src/index.css`, the Inter font link to `index.html`, and `"test": "vitest run"` to `package.json`.

- [ ] **Step 2: Write failing tests in `src/lib.test.js`**

```js
import { pctColor, fmtPct, fmtMs } from "./lib";
test("pctColor bands", () => {
  expect(pctColor(80)).toBe("green"); expect(pctColor(79.9)).toBe("amber");
  expect(pctColor(50)).toBe("amber"); expect(pctColor(49.9)).toBe("red"); expect(pctColor(null)).toBe("zinc");
});
test("formatters handle null", () => {
  expect(fmtPct(null)).toBe("—"); expect(fmtPct(66.7)).toBe("66.7%");
  expect(fmtMs(1234)).toBe("1.2 s"); expect(fmtMs(null)).toBe("—");
});
```

- [ ] **Step 3: Run the tests to confirm they fail**

Run: `cd frontend && npm test`
Expected: FAIL (cannot resolve `./lib`).

- [ ] **Step 4: Implement `lib.js` and `api.js`, then run the tests**

Run: `cd frontend && npm test`
Expected: 2 passed.

- [ ] **Step 5: Build the eight components and `App.jsx` per spec 04 and the States above**

- [ ] **Step 6: Check it in the browser**

Run the backend (Task 5) and `cd frontend && npm run dev`. With the claude-in-chrome skill or screenshots, check each spec-04 "Done when" item:
- Saved results load without pressing anything.
- Clicking r11 shows the image and all three answer columns with ✓/✗ and notes.
- Run shows live progress.

Also stop the backend and confirm the red banner appears. Reset the DB and confirm "No results yet". Then run `npm run build` and expect no errors.

- [ ] **Step 7: Commit**

```bash
git add frontend
git commit -m "Add one-page React report card"
```

---

### Task 7: Results, README, deploy

**Files:**
- Create: `README.md` (from `docs/specs/README.md`, with the blanks filled in)
- Add: `backend/data/results.db` (the full 40-row run)

- [ ] **Step 1: Make sure the run is complete and stable**

Run: `cd backend && ../.venv/Scripts/python scores.py`
Expected: `done == 20` for both setups. If there are `rate_limit` failures, it's up to the user whether to keep them (the spec says they count) or reset and re-run more slowly. Ask.

- [ ] **Step 2: Write `README.md`**

Fill in the Results table and the Recommendation (2–4 sentences: the pick, the margin, where the other one failed by tag, and the speed trade-off) from `scores.py`. Every number must match `/summary`.

- [ ] **Step 3: Commit results and README**

```bash
git add README.md backend/data/results.db
git commit -m "Add full results and recommendation"
```

- [ ] **Step 4: Publish and deploy, but only after the user confirms each step**

These are public, outward-facing steps:
1. Push to a public GitHub repo.
2. Deploy the backend on Render (spec 03 build/start commands, `GEMINI_API_KEY` env var).
3. Deploy the frontend on Vercel (root `frontend`, `VITE_API_URL`).
4. Fill `<VERCEL_URL>`, `<RENDER_URL>` and `repo_url` in `/config`, then commit.

Expected: the live page loads the saved results and opens a receipt.

---

### Task 8: Model fallback (design addendum)

**Files:** Modify `backend/config.py`, `backend/runner.py`, `backend/scores.py`, `backend/tests/test_runner.py`, `backend/tests/test_scores.py`, `frontend/src/lib.js`, `frontend/src/lib.test.js`, `frontend/src/components/{Scoreboard,ReceiptViewer,Transparency}.jsx`

**Interfaces:**
- `config.SETUPS[i]["fallbacks"]: list[str]`
- `runner.is_unavailable(exc) -> bool`: True for rate_limit, timeout, or a 404/NOT_FOUND/503/UNAVAILABLE/overloaded message.
- The `results` table gains a `model_used TEXT` column. `init_db()` adds it if missing and backfills NULLs with the setup's main model. INSERTs name their columns.
- `run_all` tries `[model] + fallbacks` minus the run's skip set. 429 and 404 add the model to the skip set. Latency is the answering call's time.
- `scores` per setup gets `answered_by: {model: count}` (ok rows). `get_receipt` setups get `model_used`. The CSV gets a `model_used` column after `setup`.
- `lib.fallbackNote(answeredBy, primary) -> string | null`, e.g. `"3 answered by gemini-3.8-flash"`.
- CLI: `python runner.py --retry-rate-limits` (same idea as `--retry-timeouts`).

**Tests (write first, watch fail):** fallback answers when the main model is rate-limited (the main model is tried only once per run, and rows record the backup's model); bad JSON does not fall back; all models unavailable gives a failed row; old rows are backfilled; `answered_by` counts and the CSV `model_used` header; `fallbackNote` returns null when only the main model answered.

**Then:** `python runner.py --retry-rate-limits` fills r16, r18 and r20; check the page in the browser.
