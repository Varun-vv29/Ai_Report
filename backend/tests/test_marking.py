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
    ok = {"status": "ok", "error": None, "shop": "A1 Medicals", "date": "05/12/2026",
          "tax": "54", "total": "1,134.00"}
    assert all(v["correct"] for v in m.mark_receipt(truth, ok).values())
    failed = {"status": "failed", "error": "rate_limit", "shop": None, "date": None, "tax": None, "total": None}
    res = m.mark_receipt(truth, failed)
    assert set(res) == {"shop", "date", "tax", "total"}
    assert all(not v["correct"] and v["note"] == "rate_limit" for v in res.values())
