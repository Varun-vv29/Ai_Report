import base64
import io
import json

import pytest
from PIL import Image

import config
import try_receipt

ANSWER = json.dumps({"shop": "FreshMart Pvt Ltd", "date": "2026-12-05", "tax": "10", "total": "110"})
FLASH = next(s for s in config.SETUPS if s["id"] == "flash")


def b64(img: Image.Image, fmt: str = "PNG", **save_kwargs) -> str:
    buf = io.BytesIO()
    img.save(buf, fmt, **save_kwargs)
    return base64.b64encode(buf.getvalue()).decode()


def opened(png: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(png))
    assert img.format == "PNG"
    return img


def test_prepare_image_accepts_data_url_and_plain_base64():
    data = b64(Image.new("RGB", (30, 20), "white"), "JPEG")
    assert opened(try_receipt.prepare_image(data)).size == (30, 20)
    assert opened(try_receipt.prepare_image(f"data:image/jpeg;base64,{data}")).size == (30, 20)


def test_prepare_image_rejects_non_image():
    with pytest.raises(ValueError, match="not an image"):
        try_receipt.prepare_image(base64.b64encode(b"hello").decode())
    with pytest.raises(ValueError, match="not an image"):
        try_receipt.prepare_image("not base64 at all!!")


def test_prepare_image_rejects_over_10_mb(monkeypatch):
    monkeypatch.setattr(try_receipt, "MAX_BYTES", 100)
    with pytest.raises(ValueError, match="10 MB"):
        try_receipt.prepare_image(b64(Image.effect_noise((64, 64), 50)))


def test_prepare_image_shrinks_large_photo():
    big = b64(Image.new("RGB", (4000, 3000), "white"), "JPEG")
    assert max(opened(try_receipt.prepare_image(big)).size) == 2000


def test_prepare_image_flattens_transparency_on_white():
    img = opened(try_receipt.prepare_image(b64(Image.new("RGBA", (10, 10), (0, 0, 0, 0)))))
    assert img.mode == "RGB" and img.getpixel((5, 5)) == (255, 255, 255)


def test_prepare_image_applies_exif_rotation():
    exif = Image.Exif()
    exif[0x0112] = 6  # "rotate 90° clockwise to display"
    data = b64(Image.new("RGB", (40, 20), "white"), "JPEG", exif=exif.tobytes())
    assert opened(try_receipt.prepare_image(data)).size == (20, 40)


def test_clean_answers():
    typed = {"shop": " FreshMart ", "date": "05/12/2026", "tax": "₹1,234.50", "total": " ", "x": "y"}
    assert try_receipt.clean_answers(typed) == {"shop": "FreshMart", "date": "2026-12-05", "tax": 1234.5}
    assert try_receipt.clean_answers({"total": None}) == {}
    with pytest.raises(ValueError, match="date"):
        try_receipt.clean_answers({"date": "soon"})
    with pytest.raises(ValueError, match="total"):
        try_receipt.clean_answers({"total": "lots"})


def test_read_receipt_marks_typed_fields_only():
    out = try_receipt.read_receipt(FLASH, b"img", {"shop": "FreshMart", "total": 110.0},
                                   call_model=lambda m, b: ANSWER)
    assert out["status"] == "ok" and out["model_used"] == FLASH["model"] and out["setup"] == "flash"
    assert out["model"] == FLASH["model"] and out["values"]["total"] == "110"
    assert out["marks"]["shop"]["correct"] is True and out["marks"]["total"]["correct"] is True
    assert out["marks"]["date"] is None and out["marks"]["tax"] is None
    assert isinstance(out["latency_ms"], int)


def test_read_receipt_wrong_answer_is_marked_wrong():
    out = try_receipt.read_receipt(FLASH, b"img", {"tax": 12.0}, call_model=lambda m, b: ANSWER)
    assert out["marks"]["tax"]["correct"] is False and "≠" in out["marks"]["tax"]["note"]


def test_read_receipt_failed_call_marks_typed_fields_wrong():
    def quota(m, b):
        raise Exception("429 RESOURCE_EXHAUSTED")

    out = try_receipt.read_receipt(FLASH, b"img", {"total": 110.0}, call_model=quota)
    assert out["status"] == "failed" and out["error"] == "rate_limit"
    assert out["marks"]["total"] == {"correct": False, "ai_clean": None, "truth_clean": 110.0, "note": "rate_limit"}
    assert out["marks"]["shop"] is None


def test_read_receipt_uses_fallback():
    def main_out(m, b):
        if m == FLASH["model"]:
            raise Exception("429 RESOURCE_EXHAUSTED")
        return ANSWER

    out = try_receipt.read_receipt(FLASH, b"img", {}, call_model=main_out)
    assert out["status"] == "ok" and out["model_used"] == FLASH["fallbacks"][0]


def test_prepare_image_refuses_huge_pixel_count_with_a_clear_message():
    buf = io.BytesIO()
    Image.new("1", (20000, 20000)).save(buf, "PNG")  # ~50 KB file, 400 million pixels
    with pytest.raises(ValueError, match="too large"):
        try_receipt.prepare_image(base64.b64encode(buf.getvalue()).decode())
