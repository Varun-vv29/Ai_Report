# Try your own receipt (design)

## Why
The exam uses 20 made-up receipts. The user wants to show, live in a demo, how both models read a
real receipt they upload, and optionally check the models against answers they type in.

## What the user sees
A new section on the sheet, "Try your own", after the receipt grid:

```
Try your own     [ Drop a receipt image here, or click to choose ]   (preview once chosen)
                 Correct answers (optional): Shop [__] Date [__] Tax [__] Total [__]
                 [ Read it ]

                 Field   Your answer   Flash              Lite
                 Shop    ...           ✓ raw answer       ✓ raw answer
                 Date    ...           ✗ raw answer       ✓ raw answer
                 ...
                 Time                  18.2 s (model)     2.1 s (model)
```

- Answers are optional. A typed field is marked with the exam's own fair marker (✓/✗ and the same
  note: raw → cleaned = answer). A blank field shows only what each model read.
- Each model's column fills in as soon as that model answers ("Reading…" until then), so Lite's
  ~2 s answer is not held up by Flash. Failures show the error (e.g. rate limit), as on the card.
- The usual backup models answer if a main model is unavailable; the column names the model used.
- Nothing is saved. The report card's scores, recommendation and CSV are unchanged.

## Goals / non-goals
- Goal: a working live demo moment on top of the saved results.
- Non-goal: adding uploads to the exam or its scores (that would change what the report card
  measures: 20 balanced receipts, the same for both models).
- Anti-goal: letting visitors of a public deployment spend the Gemini key.

## Approaches
- **A. Separate panel, one request per model (chosen).** The page sends the image to each model
  separately and shows each answer as it arrives. Reuses the runner's fallback and the marker.
- B. Add uploads to the exam (rejected: changes the measured exam; see non-goal).
- C. One request for both models (rejected: Lite's answer would wait for Flash, which can take
  minutes when backups time out).

## Rules
- **Switch: `ALLOW_TRY=1`** (my call, separate from `ALLOW_RUN`). The demo can then run read-only
  (no Run/Reset, so the saved results can't be wiped) while uploads still work. Off by default;
  `/config` reports `allow_try`; the panel is hidden when off; the endpoint answers 403.
- Endpoint `POST /try/{setup_id}` with JSON `{"image": "<base64 or data URL>", "answers": {...}}`.
  Unknown setup → 404. Not an image, or over 10 MB → 400.
- The image is opened with Pillow, converted to RGB, shrunk so its longest side is at most 2000 px,
  and sent as PNG (the model call already sends PNG).
- Typed answers go through the marker's own cleaners first (amounts drop ₹ and commas; dates are
  day-first unless they start with the year). A typed value the marker can't read → 400 naming
  the field, so the page can say "Check the date you typed".
- Response: `setup, model, model_used, status, error, raw_response, values, latency_ms, marks`
  where `marks[field]` is the marker's `{correct, ai_clean, truth_clean, note}`, or null when that
  answer was left blank.

## Left to the builder
Exact copy and spacing, matching the exercise-book design (Section, Mark, ink/pen colours).
