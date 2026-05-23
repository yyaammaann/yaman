from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from app.db import engine, Base
from app.models import *  # noqa: F401, F403 — register all models with Base
from app.prices import price_engine
from app.seed import seed_db
from app.i18n import get_t, get_lang, LANG_NAMES
from app.auth import get_session
from app.tpl import templates
from app.routes.auth import router as auth_router
from app.routes.pages import router as pages_router
from app.routes.api import router as api_router

BASE_DIR = Path(__file__).resolve().parent.parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Reset DB if schema is stale. Probe for the *newest* schema columns;
    # if any are missing, the db was built by an older version → wipe & rebuild.
    schema_probes = [
        "SELECT product_focus FROM users LIMIT 1",
        "SELECT capacity_tons FROM warehouses LIMIT 1",
        "SELECT storage_days FROM wheat_lots LIMIT 1",
        "SELECT id FROM livestock LIMIT 1",
        "SELECT id FROM ranches LIMIT 1",
        "SELECT id FROM cheese_products LIMIT 1",
        "SELECT id FROM global_trades LIMIT 1",
        "SELECT id FROM tax_receipts LIMIT 1",
        "SELECT visibility FROM orders LIMIT 1",
        "SELECT ref_no FROM bank_transactions LIMIT 1",  # NEW: wallet txns
    ]
    with engine.connect() as conn:
        stale = False
        for sql in schema_probes:
            try:
                conn.execute(text(sql))
            except Exception:
                stale = True
                break
        if stale:
            print("[YAMAN] Stale schema detected — dropping and recreating tables.")
            Base.metadata.drop_all(bind=engine)

    Base.metadata.create_all(bind=engine)
    seed_db()
    price_engine.start()
    yield
    price_engine.stop()


app = FastAPI(title="YAMAN — Bread-Wheat Index & ELÜS Exchange", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.include_router(auth_router)
app.include_router(pages_router)
app.include_router(api_router)


@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    return templates.TemplateResponse(
        "404.html",
        {
            "request": request,
            "t": get_t(request),
            "lang": get_lang(request),
            "langs": LANG_NAMES,
            "session": get_session(request),
        },
        status_code=404,
    )
