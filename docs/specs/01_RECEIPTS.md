# Spec 01 — Fake receipts + correct answers

File: `backend/make_receipts.py`. Run: `python make_receipts.py`

## Output
- `backend/data/receipts/r01.png` … `r20.png`
- `backend/data/truth.json`: a list of:
```json
{ "id": "r01", "file": "r01.png", "shop": "Sharma General Store",
  "date": "2026-12-05", "tax": 54.00, "total": 1134.00, "tags": ["clean"] }
```

## Rules
- `random.seed(42)` at the top (same receipts every time)
- Image: white, 420 px wide, height based on the number of lines, black monospace text
- Font: try `DejaVuSansMono.ttf`, else `ImageFont.load_default(size=18)`
- Make-up data: ~15 Indian-style shop names (e.g. "Sharma General Store", "A1 Medicals",
  "Krishna Bakery & Sweets", "FreshMart Pvt Ltd"), random items with qty × price
- Dates between 2026-01-01 and 2026-12-15
- Tax = 5% or 18% of subtotal, rounded to 2 decimals
- Total = subtotal − discount + tax, rounded to 2 decimals
- Receipt layout: shop name (top), address line, date line, items, Subtotal, Tax line(s),
  Discount (if any), Grand Total, "Thank you"

## Tags (5 receipts each; a receipt can have 2 tags)
| Tag | What to do |
|---|---|
| `clean` | Plain receipt, date as `05/12/2026`, amounts like `1134.00` |
| `indian_commas` | Big totals (₹10,000–₹2,00,000) printed with lakh commas: `₹1,23,456.00` |
| `split_tax` | Print `CGST 9%` and `SGST 9%` as two lines; truth tax = their sum |
| `noisy` | Rotate 2–5°, slight Gaussian blur, a few grey speckles |

Also mix date formats across non-clean receipts: `05/12/26`, `5-Dec-2026`, `2026.12.05`,
`05 DEC 2026` (always day first). Add a discount line on some receipts so Subtotal ≠ Grand Total.

## Helper needed
```python
def indian_format(amount):  # 123456.0 -> "1,23,456.00"
```

## Done when
- 20 PNGs exist and look like receipts (open 3 and check)
- `truth.json` has 20 entries and every total/tax matches what is printed
