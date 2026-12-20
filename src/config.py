"""Runtime assets are kept outside version control."""
from pathlib import Path
import os

DATA_ROOT = Path(os.getenv("IIOT_DATA_ROOT", Path(__file__).resolve().parents[1] / "local")).expanduser().resolve()
