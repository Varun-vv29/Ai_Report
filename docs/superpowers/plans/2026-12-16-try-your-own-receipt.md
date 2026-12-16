# Try Your Own Receipt Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** An upload panel where both models read a user's receipt image and, if the user typed the right answers, get marked by the exam's fair marker. Nothing is saved.

**Architecture:** A new backend module `try_receipt.py` prepares the image, cleans typed answers and calls one setup through the runner's existing fallback (`runner._answer`), marking with `marking.py`. `api.py` exposes it as `POST /try/{setup_id}` behind `ALLOW_TRY=1`. The page sends one request per setup so each column fills as soon as its model answers.

**Tech Stack:** FastAPI, Pillow, pytest · React + Vite + Tailwind, vitest

**Spec:** `docs/superpowers/specs/2026-12-16-try-your-own-receipt-design.md`

## Global Constraints

- Switch `ALLOW_TRY=1` (exact string "1"), separate from `ALLOW_RUN`; `/config` reports `allow_try`; off → endpoint 403, panel hidden.
- Nothing is written to `results.db`; scores, recommendation and CSV are unchanged.
- Image cap 10 MB (decoded bytes); longest side shrunk to at most 2000 px; sent to the model as PNG.
- Typed answers go through the marker's cleaners; an unreadable typed value is a 400 naming the field.
- Tests never call Gemini (fake `call_model`, as in `tests/test_runner.py`).
- Match the exercise-book design: `Section`, `Mark`, colours `ink`/`ink-soft`/`pen`/`tick`/`rule`.

## Review Focus

1. Upload sent as a data URL (`data:image/jpeg;base64,...`): the prefix must be stripped, not rejected.
2. Phone photo with EXIF rotation: the model must see it upright (`ImageOps.exif_transpose`).
3. PNG with transparency (RGBA): converted to RGB on white, not black.
4. Model call fails (rate limit) while answers were typed: each typed field is marked wrong with the error as its note, as in the exam.
5. User picks a new image while the old one is still being read: the old answers must not appear under the new image.

---

### Task 1: Backend: `try_receipt.py` and `POST /try/{setup_id}`

**Files:**
- Create: `backend/try_receipt.py`
- Modify: `backend/api.py`
- Test: `backend/tests/test_try_receipt.py`, `backend/tests/test_api.py`

**Interfaces:**
- Consumes: `runner._answer(setup, img_bytes, call_model, skip) -> (model, status, error, raw, values, latency_ms)`, `runner.call_gemini`, `marking.clean_amount`, `marking.clean_date`, `marking.mark_shop/mark_date/mark_amount`, `marking.FIELDS`.
- Produces:
  - `prepare_image(data: str) -> bytes`: base64 or data URL in, PNG bytes out; raises `ValueError("not an image")` / `ValueError("image over 10 MB")`.
  - `clean_answers(answers: dict) -> dict`: only non-blank fields, as marker truth values (`shop` str, `date` "YYYY-MM-DD", `tax`/`total` float); raises `ValueError(field)` for an unreadable one.
  - `read_receipt(setup: dict, img_bytes: bytes, truth: dict, call_model=runner.call_gemini) -> dict` with keys `setup, model, model_used, status, error, raw_response, values, latency_ms, marks` (`marks[field]` is `{correct, ai_clean, truth_clean, note}` or `None` when not typed; a failed call marks typed fields `correct: False` with `note = error`).
  - `api.try_allowed() -> bool`; `/config` gains `"allow_try"`; `POST /try/{setup_id}` body `{"image": str, "answers": {field: str|null}}` → `read_receipt` result; 403 when off, 404 for an unknown setup, 400 `{"detail": "..."}` for a bad image or `"Check the <field> you typed"`.

- [ ] **Step 1: Write the failing tests** in `tests/test_try_receipt.py` (build images with Pillow in memory; `b64(img, fmt)` helper):
  - `test_prepare_image_accepts_data_url_and_plain_base64`: both give bytes that open as PNG.
  - `test_prepare_image_rejects_non_image`: `base64("hello")` → `ValueError`.
  - `test_prepare_image_shrinks_large_photo`: 4000×3000 JPEG → `max(size) == 2000`.
  - `test_prepare_image_flattens_transparency_on_white`: fully transparent RGBA 10×10 → mode `RGB`, pixel `(255,255,255)`.
  - `test_prepare_image_applies_exif_rotation`: 40×20 JPEG with EXIF orientation 6 → size `(20, 40)`.
  - `test_clean_answers`: `{"shop":"FreshMart","date":"05/12/2026","tax":"₹1,234.50","total":" ","x":"y"}` → `{"shop":"FreshMart","date":"2026-12-05","tax":1234.5}`; `{"date":"soon"}` raises `ValueError("date")`.
  - `test_read_receipt_marks_typed_fields_only`: fake model returns `{"shop":"FreshMart Pvt Ltd","date":"2026-12-05","tax":"10","total":"110"}`; truth `{"shop":"FreshMart","total":110.0}` → `marks["shop"]["correct"] is True`, `marks["total"]["correct"] is True`, `marks["date"] is None`, `status == "ok"`, `model_used == setup["model"]`.
  - `test_read_receipt_failed_call_marks_typed_fields_wrong`: fake raises `Exception("429 RESOURCE_EXHAUSTED")` for every model → `status == "failed"`, `marks["total"] == {"correct": False, ..., "note": <error>}`, untyped fields `None`.
  - `test_read_receipt_uses_fallback`: main model 429s, first fallback answers → `model_used == setup["fallbacks"][0]`.
  - In `tests/test_api.py`: `test_try_refused_unless_allow_try` (403, `allow_try` False), `test_try_reads_with_fake_model` (setenv `ALLOW_TRY=1`, monkeypatch `runner.call_gemini`, POST a data URL → 200 with `marks`; DB row count unchanged), `test_try_unknown_setup_404`, `test_try_bad_answer_400` (detail mentions "date").

- [ ] **Step 2: Run them, watch them fail**

Run: `cd backend && ../.venv/Scripts/python -m pytest tests/test_try_receipt.py tests/test_api.py -q`
Expected: FAIL (`ModuleNotFoundError: try_receipt`, 404/405 on `/try`).

- [ ] **Step 3: Implement `backend/try_receipt.py` and the endpoint**

`prepare_image`: strip anything up to the first comma when the string starts with `data:`, `base64.b64decode(validate=True)`, size check, `Image.open` (wrap `UnidentifiedImageError`/`binascii.Error` as `ValueError("not an image")`), `ImageOps.exif_transpose`, paste RGBA/LA/P onto a white RGB canvas using alpha, `thumbnail((2000, 2000))`, save PNG. `read_receipt` calls `runner._answer(setup, img_bytes, call_model, {})` and marks each field in `truth` with the matching marker. Endpoint: pydantic model `TryRequest(image: str, answers: dict[str, str | None] = {})`; look the setup up in `config.SETUPS`; call `runner.call_gemini` through the module attribute at request time so tests can monkeypatch it.

- [ ] **Step 4: Run the whole backend suite**

Run: `cd backend && ../.venv/Scripts/python -m pytest -q`
Expected: all pass (53 existing + new).

- [ ] **Step 5: Commit** `backend/try_receipt.py backend/api.py backend/tests/test_try_receipt.py backend/tests/test_api.py` — "Add POST /try: read an uploaded receipt with each model (ALLOW_TRY)"

### Task 2: Frontend: "Try your own" section

**Files:**
- Create: `frontend/src/components/TryReceipt.jsx`
- Modify: `frontend/src/api.js`, `frontend/src/lib.js`, `frontend/src/lib.test.js`, `frontend/src/App.jsx`

**Interfaces:**
- Consumes: `POST /try/{setup_id}` and `config.allow_try` from Task 1; `Section`, `Mark`, `FIELDS`, `FIELD_LABELS`, `fmtMs`, `setupName`.
- Produces: `postJson(path, body)` in `api.js` (same error handling as `request`, `err.detail` set); `answersPayload(form) -> object` in `lib.js`: trims each of `FIELDS`, drops blanks.

- [ ] **Step 1: Write the failing test** in `lib.test.js`: `answersPayload({shop:" A1 ", date:"", tax:"  ", total:"110"})` → `{shop:"A1", total:"110"}`.

- [ ] **Step 2: Run** `cd frontend && npx vitest run` → FAIL (`answersPayload` not exported).

- [ ] **Step 3: Implement** `answersPayload`, `postJson`, and `TryReceipt({ setups })`, rendered in `App.jsx` after `ReceiptGrid` only when `config?.allow_try`. Section id `try`, title "Try your own", note "Upload a receipt; nothing is saved". File input (`accept="image/*"`) inside a drop zone, preview, four text inputs labelled with `FIELD_LABELS`, "Read it" button (disabled with no image or while reading). On submit, read the file as a data URL and fire one `postJson` per setup in parallel; each column shows "Reading…" until its own response. Keep a request counter in a ref and drop responses from an older request; choosing a new image clears results. Result table as in `ReceiptViewer`: rows per field (your answer, then per setup `Mark` + raw value + note), a Time row (`fmtMs(latency_ms)` and `model_used`); a failed setup shows its `error`; a 400 shows `detail` above the form.

- [ ] **Step 4: Verify**

Run: `cd frontend && npx vitest run && npm run build` → all pass, build succeeds.
Then restart the backend with `ALLOW_TRY=1` and in the browser at the 5181 page: upload `backend/data/receipts/r06.png` with total `1,28,250` → Lite column shows ✓ on Total; a plain text file shows the "not an image" message.

- [ ] **Step 5: Commit** the four modified files and `TryReceipt.jsx` — "Add Try your own panel". `App.jsx`, `lib.js` and `lib.test.js` already carry the uncommitted exercise-book redesign; with the user's OK, commit the redesign on its own first so this commit holds only the panel.
