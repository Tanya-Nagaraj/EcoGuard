import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "app" / "data"
RASTER_DIR = DATA_DIR / "rasters"
REPORTS_DIR = DATA_DIR / "reports"
MODELS_DIR = DATA_DIR / "models"

for d in (DATA_DIR, RASTER_DIR, REPORTS_DIR, MODELS_DIR):
    d.mkdir(parents=True, exist_ok=True)

MPL_CACHE_DIR = DATA_DIR / "mpl_cache"
MPL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MPL_CACHE_DIR))

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://ecoguard:ecoguard@localhost:5432/ecoguard_db",
)
GEE_SERVICE_ACCOUNT = os.getenv("GEE_SERVICE_ACCOUNT", "")
GEE_PRIVATE_KEY_PATH = os.getenv("GEE_PRIVATE_KEY_PATH", "")
GEE_PROJECT_ID = os.getenv("GEE_PROJECT_ID", "")
ENVIRONMENT_MODE = os.getenv("ECOGUARD_MODE", "auto")  # auto | demonstration | live
