import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

SEED_FILE = ROOT / "seed" / "plants.json"
FRONTEND_DIST = ROOT / "frontend" / "dist"


def data_dir() -> Path:
    return Path(os.environ.get("PLANT_DATA_DIR") or ROOT / "local_data").expanduser()


def database_path() -> Path:
    return data_dir() / "plants.db"


def photos_dir() -> Path:
    return data_dir() / "photos"
