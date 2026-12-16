"""Spec 01: draw 20 fake Indian shop receipts and save the correct answers.

Run: python make_receipts.py
"""
import json
import random
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config

random.seed(config.SEED)

WIDTH = 420
MARGIN = 12
LINE_CHARS = 36
LINE_HEIGHT = 26
FONT_SIZE = 18

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

SHOPS = [
    "Sharma General Store", "A1 Medicals", "Krishna Bakery & Sweets", "FreshMart Pvt Ltd",
    "Gupta Kirana Bhandar", "Sri Lakshmi Textiles", "Balaji Electronics", "Patel Hardware",
    "New Delhi Book Depot", "Annapurna Restaurant", "Royal Footwear", "Mehta Opticals",
    "Ganesh Stationers", "Green Leaf Organics", "City Mobile Point",
]
ADDRESSES = [
    "12, MG Road, Bengaluru", "45, Station Road, Pune", "7, Park Street, Kolkata",
    "88, Anna Salai, Chennai", "3, Linking Road, Mumbai", "21, Civil Lines, Jaipur",
]
SMALL_ITEMS = ["Rice 5kg", "Toor Dal", "Sugar 1kg", "Milk 1L", "Bread", "Paracetamol",
               "Notebook", "Pen Set", "Biscuits", "Tea 250g", "Soap", "Shampoo", "Ghee 500g"]
BIG_ITEMS = ["LED TV 43in", "Refrigerator", "Silk Saree", "Laptop", "Washing Machine",
             "Sofa Set", "Smartphone", "Air Cooler", "Gold Coin 1g"]

NON_CLEAN_DATE_FORMATS = ["dd/mm/yy", "d-Mon-yyyy", "yyyy.mm.dd", "dd MON yyyy"]
DATE_PARSE_FORMATS = ["%d/%m/%Y", "%d/%m/%y", "%d-%b-%Y", "%Y.%m.%d", "%d %b %Y"]


def indian_format(amount: float) -> str:
    """123456.0 -> '1,23,456.00' (lakh grouping, 2 decimals, no rupee sign)."""
    whole, frac = f"{abs(amount):.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    return ("-" if amount < 0 else "") + f"{whole}.{frac}"


def pick_font(size: int = FONT_SIZE) -> ImageFont.FreeTypeFont:
    for candidate in config.FONT_CANDIDATES:
        try:
            font = ImageFont.truetype(candidate, size)
        except OSError:
            continue
        if bytes(font.getmask("₹")) != bytes(font.getmask("\U000F0000")):
            return font
    raise RuntimeError(f"No font in {config.FONT_CANDIDATES} can draw the rupee sign")


def _money(amount: float, indian: bool) -> str:
    return "₹" + indian_format(amount) if indian else f"{amount:.2f}"


def _row(label: str, value: str) -> str:
    return label + " " * max(1, LINE_CHARS - len(label) - len(value)) + value


def _format_date(d: date, style: str) -> str:
    if style == "dd/mm/yyyy":
        return f"{d.day:02d}/{d.month:02d}/{d.year}"
    if style == "dd/mm/yy":
        return f"{d.day:02d}/{d.month:02d}/{d.year % 100:02d}"
    if style == "d-Mon-yyyy":
        return f"{d.day}-{MONTHS[d.month - 1]}-{d.year}"
    if style == "yyyy.mm.dd":
        return f"{d.year}.{d.month:02d}.{d.day:02d}"
    if style == "dd MON yyyy":
        return f"{d.day:02d} {MONTHS[d.month - 1].upper()} {d.year}"
    raise ValueError(style)


def _random_date() -> date:
    start = date(2026, 1, 1)
    return start + timedelta(days=random.randint(0, (date(2026, 12, 15) - start).days))


def _items(indian: bool) -> list[tuple[str, int, float]]:
    if indian:
        return [(random.choice(BIG_ITEMS), random.randint(1, 3), float(random.randint(20, 600) * 100))
                for _ in range(random.randint(1, 3))]
    return [(random.choice(SMALL_ITEMS), random.randint(1, 4), random.randint(20, 800) + random.choice([0, 0.5]))
            for _ in range(random.randint(2, 5))]


def build_receipt(n: int, tag: str) -> tuple[list[str], dict]:
    indian = tag == "indian_commas"
    shop = random.choice(SHOPS)
    when = _random_date()
    date_style = "dd/mm/yyyy" if tag == "clean" else NON_CLEAN_DATE_FORMATS[(n - 6) % 4]
    has_discount = tag != "clean" and n % 2 == 0
    split = tag == "split_tax"
    rate = random.choice([5, 18])

    while True:
        items = _items(indian)
        subtotal = round(sum(round(q * p, 2) for _, q, p in items), 2)
        discount = round(subtotal * random.choice([0.05, 0.10]), 2) if has_discount else 0.0
        if split:
            half = round(subtotal * rate / 200, 2)
            tax_lines = [(f"CGST {rate / 2:g}%", half), (f"SGST {rate / 2:g}%", half)]
        else:
            tax_lines = [(f"GST {rate}%", round(subtotal * rate / 100, 2))]
        tax = round(sum(v for _, v in tax_lines), 2)
        total = round(subtotal - discount + tax, 2)
        if not indian or 10000 <= total <= 200000:
            break

    lines = [shop.center(LINE_CHARS).rstrip(), random.choice(ADDRESSES).center(LINE_CHARS).rstrip(),
             f"Date: {_format_date(when, date_style)}", "-" * LINE_CHARS]
    for name, qty, price in items:
        lines.append(_row(name, _money(round(qty * price, 2), indian)))
        lines.append(f"  {qty} x {_money(price, indian)}")
    lines.append("-" * LINE_CHARS)
    lines.append(_row("Subtotal", _money(subtotal, indian)))
    lines += [_row(label, _money(value, indian)) for label, value in tax_lines]
    if has_discount:
        lines.append(_row("Discount", "-" + _money(discount, indian)))
    lines.append(_row("Grand Total", _money(total, indian)))
    lines += ["-" * LINE_CHARS, "Thank you".center(LINE_CHARS).rstrip()]

    rid = f"r{n:02d}"
    truth = {"id": rid, "file": f"{rid}.png", "shop": shop, "date": when.isoformat(),
             "tax": tax, "total": total, "tags": [tag]}
    return lines, truth


def _amount(line: str) -> float:
    return abs(float(line.split()[-1].replace("₹", "").replace(",", "")))


def parse_printed(lines: list[str]) -> dict:
    out = {"shop": lines[0].strip(), "discount": 0.0, "tax": 0.0}
    for line in lines:
        if line.startswith("Date: "):
            text = line[len("Date: "):]
            for fmt in DATE_PARSE_FORMATS:
                try:
                    out["date"] = datetime.strptime(text, fmt).date().isoformat()
                    break
                except ValueError:
                    pass
        elif line.startswith("Subtotal"):
            out["subtotal"] = _amount(line)
        elif line.startswith(("GST", "CGST", "SGST")):
            out["tax"] = round(out["tax"] + _amount(line), 2)
        elif line.startswith("Discount"):
            out["discount"] = _amount(line)
        elif line.startswith("Grand Total"):
            out["total"] = _amount(line)
    return out


def generate_all() -> list[tuple[list[str], dict]]:
    random.seed(config.SEED)
    return [build_receipt(n, config.TAGS[(n - 1) // 5]) for n in range(1, 21)]


def render(lines: list[str], noisy: bool) -> Image.Image:
    font = pick_font()
    img = Image.new("RGB", (WIDTH, MARGIN * 2 + LINE_HEIGHT * len(lines)), "white")
    draw = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        draw.text((MARGIN, MARGIN + i * LINE_HEIGHT), line, font=font, fill="black")
    if noisy:
        angle = random.uniform(2, 5) * random.choice([-1, 1])
        img = img.rotate(angle, resample=Image.BICUBIC, expand=True, fillcolor="white")
        img = img.filter(ImageFilter.GaussianBlur(random.uniform(0.6, 1.0)))
        draw = ImageDraw.Draw(img)
        for _ in range(random.randint(30, 60)):
            x, y = random.randrange(img.width), random.randrange(img.height)
            r = random.randint(1, 2)
            grey = random.randint(100, 180)
            draw.ellipse((x, y, x + r, y + r), fill=(grey, grey, grey))
    return img


def _self_check(items: list[tuple[list[str], dict]]) -> None:
    if len(items) != 20:
        raise AssertionError(f"expected 20 receipts, got {len(items)}")
    counts = Counter(t["tags"][0] for _, t in items)
    if any(counts[tag] != 5 for tag in config.TAGS) or any(len(t["tags"]) != 1 for _, t in items):
        raise AssertionError(f"tag counts wrong: {dict(counts)}")
    for lines, t in items:
        p = parse_printed(lines)
        if (p["shop"], p.get("date"), p["tax"], p.get("total")) != (t["shop"], t["date"], t["tax"], t["total"]):
            raise AssertionError(f"{t['id']}: printed {p} does not match truth {t}")


def main(receipts_dir: Path | None = None, truth_file: Path | None = None) -> list[dict]:
    receipts_dir = Path(receipts_dir or config.RECEIPTS_DIR)
    truth_file = Path(truth_file or config.TRUTH_FILE)
    items = generate_all()
    _self_check(items)
    receipts_dir.mkdir(parents=True, exist_ok=True)
    for lines, t in items:
        render(lines, noisy=t["tags"] == ["noisy"]).save(receipts_dir / t["file"])
    truths = [t for _, t in items]
    truth_file.parent.mkdir(parents=True, exist_ok=True)
    truth_file.write_text(json.dumps(truths, indent=2, ensure_ascii=False), encoding="utf-8")
    return truths


if __name__ == "__main__":
    out = main()
    print(f"Wrote {len(out)} receipts to {config.RECEIPTS_DIR} and {config.TRUTH_FILE}")
