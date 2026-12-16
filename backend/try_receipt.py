"""Try your own receipt: read one uploaded image with one setup and mark any typed answers.

Nothing is saved; the report card's scores are unchanged.
"""
import base64
import binascii
import io

from PIL import Image, ImageOps, UnidentifiedImageError

import runner
from marking import FIELDS, clean_amount, clean_date, mark_amount, mark_date, mark_shop

MAX_BYTES = 10 * 1024 * 1024
MAX_SIDE = 2000
MAX_PIXELS = 50_000_000  # a 50-megapixel photo; bigger risks running out of memory
MARKERS = {"shop": mark_shop, "date": mark_date, "tax": mark_amount, "total": mark_amount}


def prepare_image(data: str) -> bytes:
    """Base64 (or a data URL) in; an upright RGB PNG, longest side at most 2000 px, out."""
    if data.startswith("data:"):
        data = data.split(",", 1)[-1]
    try:
        raw = base64.b64decode(data, validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("not an image")
    if len(raw) > MAX_BYTES:
        raise ValueError("image over 10 MB")
    try:
        img = Image.open(io.BytesIO(raw))
        if img.width * img.height > MAX_PIXELS:
            raise ValueError("image too large: over 50 megapixels")
        img.load()
    except Image.DecompressionBombError:
        raise ValueError("image too large: over 50 megapixels")
    except (UnidentifiedImageError, OSError):
        raise ValueError("not an image")
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        flat = Image.new("RGB", rgba.size, "white")
        flat.paste(rgba, mask=rgba.getchannel("A"))
        img = flat
    else:
        img = img.convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def clean_answers(answers: dict) -> dict:
    """Typed answers as answer-key values; blanks are dropped. Unreadable → ValueError(field)."""
    out = {}
    for field in FIELDS:
        value = answers.get(field)
        if value is None or str(value).strip() == "":
            continue
        if field == "shop":
            out[field] = str(value).strip()
            continue
        cleaned = clean_date(value) if field == "date" else clean_amount(value)
        if cleaned is None:
            raise ValueError(field)
        out[field] = cleaned
    return out


def read_receipt(setup: dict, img_bytes: bytes, truth: dict, call_model=None) -> dict:
    """One setup reads the image (with its usual fallbacks); typed fields are marked."""
    model_used, status, error, raw, values, latency_ms = runner._answer(
        setup, img_bytes, call_model or runner.call_gemini, {})
    marks = {}
    for field in FIELDS:
        if field not in truth:
            marks[field] = None
        elif status == "failed":
            marks[field] = {"correct": False, "ai_clean": None, "truth_clean": truth[field], "note": error}
        else:
            correct, ai_clean, truth_clean, note = MARKERS[field](values.get(field), truth[field])
            marks[field] = {"correct": correct, "ai_clean": ai_clean, "truth_clean": truth_clean, "note": note}
    return {"setup": setup["id"], "model": setup["model"], "model_used": model_used, "status": status,
            "error": error, "raw_response": raw, "values": values, "latency_ms": latency_ms, "marks": marks}
