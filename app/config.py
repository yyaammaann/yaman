import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Database — on hosts with ephemeral disks (Render free tier), allow override.
# Default to local file for dev; in prod set YAMAN_DB_PATH=/var/data/yaman.db
# or a persistent disk path.
_default_db = BASE_DIR / "yaman.db"
DB_PATH = Path(os.getenv("YAMAN_DB_PATH", str(_default_db)))
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DB_PATH}")

# Secret — MUST be overridden in production via YAMAN_SECRET env var
SECRET_KEY = os.getenv("YAMAN_SECRET", "yaman-bread-wheat-secret-key-changeme")

# Lending rules
LTV_CAP = 0.50           # NO loan above 50% of collateral market value
INTEREST_PCT = 0.05      # 5% fixed interest on principal

# Tax rules
TAX_RATE_VAT = 0.18      # 18% KDV on commodity trades

# FX / pricing
USD_TRY_DEFAULT = 32.50  # Starting USD/TRY (random-walks live)
EUR_TRY_DEFAULT = 35.20  # Starting EUR/TRY (random-walks live)
TICK_INTERVAL = 2.0

# Cookies
SESSION_COOKIE = "yaman_session"
LANG_COOKIE = "yaman_lang"

# Brand
BRAND_NAME = "YAMAN"
BRAND_COLOR_HEX = "#dc2626"  # red-600
