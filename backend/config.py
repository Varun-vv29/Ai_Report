"""Settings shared by every backend module.

Modules read these as `config.X` at call time, so tests can monkeypatch them.
"""
from pathlib import Path

from dotenv import load_dotenv

SEED = 42

BACKEND_DIR = Path(__file__).resolve().parent
DATA_DIR = BACKEND_DIR / "data"
RECEIPTS_DIR = DATA_DIR / "receipts"
TRUTH_FILE = DATA_DIR / "truth.json"
DB_FILE = DATA_DIR / "results.db"
ENV_FILE = BACKEND_DIR / ".env"


def load_env(path: Path = ENV_FILE) -> None:
    """Read settings such as GEMINI_API_KEY from backend/.env (kept out of git).

    A variable already set in the environment wins, so a host's settings or a
    one-off `$env:GEMINI_API_KEY = ...` override the file. A missing file is fine.
    """
    load_dotenv(path, override=False)


load_env()

TAGS = ["clean", "indian_commas", "split_tax", "noisy"]

# Monospace fonts that draw the rupee sign. Pillow's load_default is not used on
# purpose: it is not monospace and draws "₹" as a box.
FONT_CANDIDATES = [
    "DejaVuSansMono.ttf",
    "C:/Windows/Fonts/consola.ttf",
    "C:/Windows/Fonts/CascadiaMono.ttf",
    "C:/Windows/Fonts/cour.ttf",
]

# The two setups under test. Adding a model is one line here.
# (gemini-3.5 is the newest generation offering both Flash and Flash-Lite as of 2026-12-16.)
# "fallbacks" answer in order when the main model is unavailable (quota, missing, overloaded,
# timeout). Their answers count in the score and are labelled with the model that gave them.
# Left out: gemini-3.6-flash (shares gemini-3.5-flash's free-tier quota) and gemini-2.5-*
# ("no longer available to new users", 404 as of 2026-12-16).
SETUPS = [
    {"id": "flash", "model": "gemini-3.5-flash",
     "fallbacks": ["gemini-3.8-flash", "gemini-3.7-flash"]},
    {"id": "lite", "model": "gemini-3.5-flash-lite",
     "fallbacks": ["gemini-3.1-flash-lite"]},
]

# Same prompt for both setups; shown publicly in the UI.
PROMPT = """You are reading a photo of a shop receipt.
Return ONLY a JSON object with exactly these keys:
"shop": the shop name as printed,
"date": the receipt date as printed,
"tax": the total tax amount (add up all tax lines),
"total": the final amount paid (grand total after discounts).
If a value is not visible, use null."""

SLEEP_SECONDS = 5          # free tier rate limit
REQUEST_TIMEOUT_MS = 120_000  # Flash answers take up to ~60 s; 120 s judges reading, not speed
