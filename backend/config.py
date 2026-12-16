"""Settings shared by every backend module.

Modules read these as `config.X` at call time, so tests can monkeypatch them.
"""
from pathlib import Path

SEED = 42

BACKEND_DIR = Path(__file__).resolve().parent
DATA_DIR = BACKEND_DIR / "data"
RECEIPTS_DIR = DATA_DIR / "receipts"
TRUTH_FILE = DATA_DIR / "truth.json"
DB_FILE = DATA_DIR / "results.db"

TAGS = ["clean", "indian_commas", "split_tax", "noisy"]

# Monospace fonts that draw the rupee sign. Pillow's load_default is not used on
# purpose: it is not monospace and draws "₹" as a box.
FONT_CANDIDATES = [
    "DejaVuSansMono.ttf",
    "C:/Windows/Fonts/consola.ttf",
    "C:/Windows/Fonts/CascadiaMono.ttf",
    "C:/Windows/Fonts/cour.ttf",
]
