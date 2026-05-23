from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import func
from app.db import SessionLocal
from app.models import (
    User, Warehouse, WheatLot, WarehouseReceipt, LoanRequest, Loan,
    Livestock, Ranch, CheeseProduct, GlobalTrade, TaxReceipt, Order,
    BankTransaction,
)
from app.auth import get_session, hash_password, create_session, SESSION_COOKIE
from app.i18n import get_t, get_lang, LANG_NAMES
from app.prices import price_engine
from app.tpl import templates

router = APIRouter()


def _ctx(request: Request, session=None, **extra):
    return {
        "request": request,
        "t": get_t(request),
        "lang": get_lang(request),
        "langs": LANG_NAMES,
        "session": session,
        "latest_price": price_engine.get_latest(),
        **extra,
    }


# ── Landing & dashboards ──────────────────────────────────────────────────────
@router.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", _ctx(request, get_session(request)))


@router.get("/dashboard")
def dashboard(request: Request):
    s = get_session(request)
    if not s:
        return RedirectResponse("/login", status_code=302)
    role = s.get("role", "")
    if role == "farmer":    return RedirectResponse("/farmer",    status_code=302)
    if role == "warehouse": return RedirectResponse("/warehouse", status_code=302)
    if role == "lender":    return RedirectResponse("/lender",    status_code=302)
    if role == "trader":    return RedirectResponse("/global-market", status_code=302)
    return RedirectResponse("/profile", status_code=302)


# ── Portfolio (was Farmer Dashboard) ──────────────────────────────────────────
@router.get("/farmer", response_class=HTMLResponse)
def farmer_page(request: Request):
    s = get_session(request)
    if not s:
        return RedirectResponse("/login", status_code=302)
    db = SessionLocal()
    try:
        uid = s["uid"]
        receipts = (db.query(WarehouseReceipt)
                      .filter(WarehouseReceipt.farmer_id == uid)
                      .order_by(WarehouseReceipt.issued_at.desc()).all())
        lots = (db.query(WheatLot)
                  .filter(WheatLot.farmer_id == uid)
                  .order_by(WheatLot.created_at.desc()).all())
        loan_reqs = (db.query(LoanRequest)
                       .filter(LoanRequest.farmer_id == uid)
                       .order_by(LoanRequest.created_at.desc()).all())
        active_receipts = [r for r in receipts if r.status == "active"]
        user = db.get(User, uid)
        return templates.TemplateResponse("farmer.html", _ctx(
            request, s, receipts=receipts, lots=lots,
            loan_reqs=loan_reqs, active_receipts=active_receipts, me=user,
        ))
    finally:
        db.close()


# ── Warehouse console ─────────────────────────────────────────────────────────
@router.get("/warehouse", response_class=HTMLResponse)
def warehouse_page(request: Request):
    s = get_session(request)
    if not s or s["role"] != "warehouse":
        return RedirectResponse("/login", status_code=302)
    db = SessionLocal()
    try:
        warehouses = db.query(Warehouse).filter(Warehouse.operator_id == s["uid"]).all()
        wh_data = []
        for w in warehouses:
            used = db.query(func.coalesce(func.sum(WheatLot.quantity_tons), 0.0)).filter(
                WheatLot.warehouse_id == w.id,
                WheatLot.status == "approved",
            ).scalar() or 0.0
            pending_qty = db.query(func.coalesce(func.sum(WheatLot.quantity_tons), 0.0)).filter(
                WheatLot.warehouse_id == w.id,
                WheatLot.status == "pending",
            ).scalar() or 0.0
            free = max(0.0, w.capacity_tons - used)
            occupants = (db.query(WheatLot)
                           .filter(WheatLot.warehouse_id == w.id,
                                   WheatLot.status == "approved")
                           .order_by(WheatLot.created_at.desc()).all())
            wh_data.append({
                "wh": w,
                "used": used,
                "free": free,
                "free_pct": (free / w.capacity_tons * 100.0) if w.capacity_tons else 0.0,
                "used_pct": (used / w.capacity_tons * 100.0) if w.capacity_tons else 0.0,
                "pending_qty": pending_qty,
                "occupants": occupants,
            })

        wh_ids = [w.id for w in warehouses]
        pending = (db.query(WheatLot)
                     .filter(WheatLot.warehouse_id.in_(wh_ids),
                             WheatLot.status == "pending")
                     .order_by(WheatLot.created_at.desc()).all()) if wh_ids else []
        issued = (db.query(WarehouseReceipt)
                    .filter(WarehouseReceipt.warehouse_id.in_(wh_ids))
                    .order_by(WarehouseReceipt.issued_at.desc()).all()) if wh_ids else []
        return templates.TemplateResponse("warehouse.html", _ctx(
            request, s, wh_data=wh_data, pending_lots=pending,
            issued_receipts=issued,
        ))
    finally:
        db.close()


# ── Lender desk ───────────────────────────────────────────────────────────────
@router.get("/lender", response_class=HTMLResponse)
def lender_page(request: Request):
    s = get_session(request)
    if not s or s["role"] != "lender":
        return RedirectResponse("/login", status_code=302)
    db = SessionLocal()
    try:
        open_reqs = (db.query(LoanRequest)
                       .filter(LoanRequest.status == "open")
                       .order_by(LoanRequest.created_at.desc()).all())
        my_loans = (db.query(Loan)
                      .filter(Loan.lender_id == s["uid"])
                      .order_by(Loan.funded_at.desc()).all())
        price = price_engine.get_latest()["price_try"]
        enriched = [(lr, round(lr.receipt.quantity_tons * price, 2)) for lr in open_reqs]
        me = db.get(User, s["uid"])
        return templates.TemplateResponse("lender.html", _ctx(
            request, s, open_reqs=enriched, my_loans=my_loans, me=me,
        ))
    finally:
        db.close()


@router.get("/receipts/{rid}", response_class=HTMLResponse)
def receipt_detail(rid: int, request: Request):
    s = get_session(request)
    if not s:
        return RedirectResponse("/login", status_code=302)
    db = SessionLocal()
    try:
        receipt = db.get(WarehouseReceipt, rid)
        if not receipt:
            return templates.TemplateResponse("404.html", _ctx(request, s), status_code=404)
        return templates.TemplateResponse("receipt.html", _ctx(request, s, receipt=receipt))
    finally:
        db.close()


@router.get("/loans/{lid}", response_class=HTMLResponse)
def loan_detail(lid: int, request: Request):
    s = get_session(request)
    if not s:
        return RedirectResponse("/login", status_code=302)
    db = SessionLocal()
    try:
        loan = db.get(Loan, lid)
        if not loan:
            return templates.TemplateResponse("404.html", _ctx(request, s), status_code=404)
        return templates.TemplateResponse("loan.html", _ctx(request, s, loan=loan))
    finally:
        db.close()


# ── Profile ───────────────────────────────────────────────────────────────────
@router.get("/profile", response_class=HTMLResponse)
def profile_page(request: Request):
    s = get_session(request)
    if not s:
        return RedirectResponse("/login", status_code=302)
    db = SessionLocal()
    try:
        me = db.get(User, s["uid"])
        receipts = db.query(TaxReceipt).filter(TaxReceipt.user_id == me.id)\
                     .order_by(TaxReceipt.paid_at.desc()).all()
        trades = db.query(GlobalTrade).filter(GlobalTrade.user_id == me.id)\
                   .order_by(GlobalTrade.executed_at.desc()).all()
        return templates.TemplateResponse("profile.html",
            _ctx(request, s, me=me, tax_receipts=receipts, trades=trades))
    finally:
        db.close()


# ── Registration ──────────────────────────────────────────────────────────────
@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    if get_session(request):
        return RedirectResponse("/dashboard", status_code=302)
    return templates.TemplateResponse("register.html",
        _ctx(request, None, error=None))


@router.post("/register")
def register_submit(request: Request,
                    email: str = Form(...),
                    name: str = Form(...),
                    password: str = Form(...),
                    role: str = Form(...),
                    product_focus: str = Form("mixed"),
                    country: str = Form("TR"),
                    kyc_id_no: str = Form(""),
                    face_ok: str = Form("")):
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == email).first():
            return templates.TemplateResponse("register.html",
                _ctx(request, None, error="E-posta zaten kayıtlı / Email already in use"),
                status_code=400)
        if role not in {"farmer", "warehouse", "lender", "trader"}:
            role = "trader"
        if product_focus not in {"wheat", "cattle", "sheep", "cheese", "mixed"}:
            product_focus = "mixed"
        kyc_face = (face_ok == "on")
        u = User(
            email=email, name=name,
            hashed_password=hash_password(password),
            role=role, product_focus=product_focus, country=country,
            try_balance=10_000.0, usd_balance=500.0,    # welcome credit
            kyc_status="verified" if (kyc_id_no and kyc_face) else "pending",
            kyc_id_no=kyc_id_no or None,
            kyc_face_ok=kyc_face,
        )
        db.add(u); db.commit(); db.refresh(u)
        token = create_session(u.id, u.role, u.name)
        resp = RedirectResponse("/dashboard", status_code=302)
        resp.set_cookie(SESSION_COOKIE, token, httponly=True, samesite="lax", max_age=86400 * 7)
        return resp
    finally:
        db.close()


# ── Livestock ─────────────────────────────────────────────────────────────────
@router.get("/livestock", response_class=HTMLResponse)
def livestock_page(request: Request):
    s = get_session(request)
    db = SessionLocal()
    try:
        listings = db.query(Livestock).filter(Livestock.listed == True)\
                     .order_by(Livestock.created_at.desc()).all()
        me = db.get(User, s["uid"]) if s else None
        return templates.TemplateResponse("livestock.html",
            _ctx(request, s, listings=listings, me=me))
    finally:
        db.close()


# ── Ranches ───────────────────────────────────────────────────────────────────
@router.get("/ranches", response_class=HTMLResponse)
def ranches_page(request: Request):
    s = get_session(request)
    db = SessionLocal()
    try:
        ranches = db.query(Ranch).order_by(Ranch.for_sale.desc(), Ranch.price_usd.desc()).all()
        me = db.get(User, s["uid"]) if s else None
        return templates.TemplateResponse("ranches.html",
            _ctx(request, s, ranches=ranches, me=me))
    finally:
        db.close()


# ── Cheese market (Italy) ─────────────────────────────────────────────────────
@router.get("/cheese", response_class=HTMLResponse)
def cheese_page(request: Request):
    s = get_session(request)
    db = SessionLocal()
    try:
        cheeses = db.query(CheeseProduct).order_by(CheeseProduct.region, CheeseProduct.name).all()
        me = db.get(User, s["uid"]) if s else None
        return templates.TemplateResponse("cheese.html",
            _ctx(request, s, cheeses=cheeses, me=me))
    finally:
        db.close()


# ── Global commodity market ───────────────────────────────────────────────────
@router.get("/global-market", response_class=HTMLResponse)
def global_market_page(request: Request):
    s = get_session(request)
    db = SessionLocal()
    try:
        trades = db.query(GlobalTrade)\
                   .order_by(GlobalTrade.executed_at.desc()).limit(50).all()
        me = db.get(User, s["uid"]) if s else None

        # My open limit orders
        my_orders = []
        if me:
            my_orders = (db.query(Order)
                           .filter(Order.user_id == me.id, Order.status == "OPEN")
                           .order_by(Order.created_at.desc()).all())

        return templates.TemplateResponse("global_market.html",
            _ctx(request, s, trades=trades, me=me, my_orders=my_orders))
    finally:
        db.close()


# ── Wallet ────────────────────────────────────────────────────────────────────
TR_BANKS_LIST = [
    "Ziraat Bankası", "İş Bankası", "Garanti BBVA", "Akbank", "Yapı Kredi",
    "QNB Finansbank", "Halkbank", "VakıfBank", "Denizbank", "Enpara",
    "TEB", "ING Türkiye",
]


@router.get("/wallet", response_class=HTMLResponse)
def wallet_page(request: Request):
    s = get_session(request)
    if not s:
        return RedirectResponse("/login", status_code=302)
    db = SessionLocal()
    try:
        me = db.get(User, s["uid"])
        txns = (db.query(BankTransaction)
                  .filter(BankTransaction.user_id == me.id)
                  .order_by(BankTransaction.created_at.desc()).limit(50).all())
        return templates.TemplateResponse("wallet.html", _ctx(
            request, s, me=me, txns=txns, banks=TR_BANKS_LIST,
        ))
    finally:
        db.close()


# ── Tax ───────────────────────────────────────────────────────────────────────
@router.get("/tax", response_class=HTMLResponse)
def tax_page(request: Request):
    s = get_session(request)
    if not s:
        return RedirectResponse("/login", status_code=302)
    db = SessionLocal()
    try:
        me = db.get(User, s["uid"])
        receipts = db.query(TaxReceipt).filter(TaxReceipt.user_id == me.id)\
                     .order_by(TaxReceipt.paid_at.desc()).all()
        trades = db.query(GlobalTrade).filter(GlobalTrade.user_id == me.id)\
                   .order_by(GlobalTrade.executed_at.desc()).all()
        return templates.TemplateResponse("tax.html",
            _ctx(request, s, me=me, tax_receipts=receipts, trades=trades))
    finally:
        db.close()
