from fastapi import APIRouter, Request, Form
from fastapi.responses import RedirectResponse, JSONResponse, HTMLResponse
from app.db import SessionLocal
from app.models import User
from app.auth import verify_password, create_session, get_session
from app.auth import SESSION_COOKIE
from app.i18n import get_t, get_lang, LANG_NAMES, TRANSLATIONS
from app.config import LANG_COOKIE
from app.tpl import templates

router = APIRouter()


def _base_ctx(request: Request, session):
    return {
        "request": request,
        "t": get_t(request),
        "lang": get_lang(request),
        "langs": LANG_NAMES,
        "session": session,
    }


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    s = get_session(request)
    if s:
        return RedirectResponse("/dashboard", status_code=302)
    ctx = _base_ctx(request, None)
    ctx["error"] = None
    return templates.TemplateResponse("login.html", ctx)


@router.post("/login")
def login(request: Request, email: str = Form(...), password: str = Form(...)):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if not user or not verify_password(password, user.hashed_password):
            ctx = _base_ctx(request, None)
            ctx["error"] = get_t(request)["invalid_credentials"]
            return templates.TemplateResponse("login.html", ctx, status_code=401)
        token = create_session(user.id, user.role, user.name)
        resp = RedirectResponse("/dashboard", status_code=302)
        resp.set_cookie(SESSION_COOKIE, token, httponly=True, samesite="lax", max_age=86400 * 7)
        return resp
    finally:
        db.close()


@router.get("/logout")
def logout():
    resp = RedirectResponse("/", status_code=302)
    resp.delete_cookie(SESSION_COOKIE)
    return resp


@router.post("/lang/{code}")
def set_lang(code: str):
    if code not in TRANSLATIONS:
        code = "en"
    resp = JSONResponse({"ok": True})
    resp.set_cookie(LANG_COOKIE, code, httponly=False, samesite="lax", max_age=86400 * 365)
    return resp
