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
    assert bytes(f.getmask("₹")) != bytes(f.getmask("\U000F0000"))
    assert f.getlength("i") == f.getlength("W")


def test_twenty_receipts_one_tag_each_five_per_tag():
    items = mr.generate_all()
    assert [t["id"] for _, t in items] == [f"r{n:02d}" for n in range(1, 21)]
    assert all(len(t["tags"]) == 1 for _, t in items)
    assert Counter(t["tags"][0] for _, t in items) == {
        "clean": 5, "indian_commas": 5, "split_tax": 5, "noisy": 5}


def test_truth_matches_printed_lines():
    for lines, t in mr.generate_all():
        p = mr.parse_printed(lines)
        assert (p["shop"], p["date"], p["tax"], p["total"]) == (t["shop"], t["date"], t["tax"], t["total"])
        assert t["total"] == round(p["subtotal"] - p["discount"] + p["tax"], 2)


def test_clean_is_strict_baseline():
    for lines, t in mr.generate_all():
        if t["tags"] == ["clean"]:
            text = "\n".join(lines)
            assert "Discount" not in text and "₹" not in text
            assert re.search(r"Date: \d{2}/\d{2}/\d{4}$", text, re.M)


def test_indian_commas_range_and_format():
    for lines, t in mr.generate_all():
        if t["tags"] == ["indian_commas"]:
            assert 10000 <= t["total"] <= 200000
            assert any("Grand Total" in l and "₹" + mr.indian_format(t["total"]) in l for l in lines)


def test_split_tax_two_equal_half_rate_lines():
    for lines, t in mr.generate_all():
        if t["tags"] == ["split_tax"]:
            c = [l for l in lines if l.startswith("CGST")]
            s = [l for l in lines if l.startswith("SGST")]
            assert len(c) == len(s) == 1
            assert c[0].split()[1] == s[0].split()[1] in ("9%", "2.5%")


def test_dates_in_range_and_all_formats_used():
    items = mr.generate_all()
    for _, t in items:
        assert date(2026, 1, 1) <= date.fromisoformat(t["date"]) <= date(2026, 12, 15)
    date_lines = [l for lines, t in items if t["tags"] != ["clean"] for l in lines if l.startswith("Date:")]
    for pat in [r"\d{2}/\d{2}/\d{2}$", r"\d{1,2}-[A-Z][a-z]{2}-\d{4}$",
                r"\d{4}\.\d{2}\.\d{2}$", r"\d{2} [A-Z]{3} \d{4}$"]:
        assert any(re.search(pat, l) for l in date_lines), pat


def test_some_discounts_on_non_clean():
    with_discount = [t for lines, t in mr.generate_all() if any(l.startswith("Discount") for l in lines)]
    assert len(with_discount) >= 3


def test_main_writes_files_and_is_reproducible(tmp_path):
    a = mr.main(tmp_path / "a", tmp_path / "a.json")
    b = mr.main(tmp_path / "b", tmp_path / "b.json")
    assert a == b and len(a) == 20
    assert (tmp_path / "a" / "r20.png").read_bytes() == (tmp_path / "b" / "r20.png").read_bytes()
