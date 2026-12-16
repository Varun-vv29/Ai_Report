import json
import tempfile
from pathlib import Path

import pytest
from PIL import Image

import config

# Importing api builds the app, which opens the database. Point it at a throwaway file
# before any test module is imported, so tests never touch the real data/results.db.
config.DB_FILE = Path(tempfile.mkdtemp(prefix="report-card-tests-")) / "results.db"

TMP_TRUTH = [
    {"id": "r01", "file": "r01.png", "shop": "A1 Medicals", "date": "2026-12-05",
     "tax": 54.0, "total": 1134.0, "tags": ["clean"]},
    {"id": "r02", "file": "r02.png", "shop": "Sharma General Store", "date": "2026-03-14",
     "tax": 180.0, "total": 1180.0, "tags": ["split_tax"]},
    {"id": "r03", "file": "r03.png", "shop": "FreshMart Pvt Ltd", "date": "2026-07-01",
     "tax": 25.5, "total": 535.5, "tags": ["noisy"]},
]


@pytest.fixture
def tmp_data(tmp_path, monkeypatch):
    receipts = tmp_path / "receipts"
    receipts.mkdir()
    for t in TMP_TRUTH:
        Image.new("RGB", (10, 10), "white").save(receipts / t["file"])
    truth_file = tmp_path / "truth.json"
    truth_file.write_text(json.dumps(TMP_TRUTH), encoding="utf-8")
    monkeypatch.setattr(config, "TRUTH_FILE", truth_file)
    monkeypatch.setattr(config, "RECEIPTS_DIR", receipts)
    monkeypatch.setattr(config, "DB_FILE", tmp_path / "results.db")
    return tmp_path


@pytest.fixture(autouse=True)
def no_real_api_key(monkeypatch):
    """No test may reach Gemini: hide any key from the shell or backend/.env.

    setenv-then-delenv makes monkeypatch restore the original state afterwards,
    even if a test sets the variable itself.
    """
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
