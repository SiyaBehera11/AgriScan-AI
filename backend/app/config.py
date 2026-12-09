from pathlib import Path
import os

from ml.config import DEFAULT_OUTPUT_DIR

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DATABASE_URL = f"sqlite:///{(DATA_DIR / 'agriscan.db').as_posix()}"
UPLOAD_DIR = BASE_DIR / "uploads"
MODEL_DIR = Path(os.environ.get("AGRISCAN_MODEL_DIR", str(DEFAULT_OUTPUT_DIR))).expanduser().resolve()
MAX_UPLOAD_BYTES = int(os.environ.get("AGRISCAN_MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))
MIN_IMAGE_DIMENSION = 64
MAX_IMAGE_DIMENSION = 8192
MAX_IMAGE_PIXELS = 40_000_000
CONFIDENCE_THRESHOLD = float(os.environ.get("AGRISCAN_CONFIDENCE_THRESHOLD", "0.60"))
if MAX_UPLOAD_BYTES <= 0:
    raise ValueError("AGRISCAN_MAX_UPLOAD_BYTES must be positive")
if not 0 <= CONFIDENCE_THRESHOLD <= 1:
    raise ValueError("AGRISCAN_CONFIDENCE_THRESHOLD must be between zero and one")
