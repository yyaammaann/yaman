import asyncio
import json
from datetime import datetime, timedelta
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.db import get_db
from app.models import (
    User, WheatLot, Warehouse, WarehouseReceipt, LoanRequest, Loan,
    Livestock, Ranch, CheeseProduct, GlobalTrade, TaxReceipt, Order,
    BankTransaction,
)
import secrets
from app.prices import price_engine
from app.auth import get_session
from app.utils import generate_receipt_no, max_loan_amount
from app.config import LTV_CAP, INTEREST_PCT, TAX_RATE_VAT

router = APIRouter(prefix="/api")


# ── Price ──────────────────────────────────────────────────────────────────────
@router.get("/price")
def price_now():
    return price_engine.get_latest()


@router.get("/price/history")
def price_history(n: int = 60):
    return price_engine.get_history(max(10, min(n, 500)))


@router.get("/price/stream")
async def price_stream(request: Request):
    q = price_engine.subscribe()

    async def gen():
        try:
            yield f"data: {json.dumps(price_engine.get_latest())}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    tick = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield f"data: {json.dumps(tick.as_dict())}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            price_engine.unsubscribe(q)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ── Deposits ───────────────────────────────────────────────────────────────────
class DepositDecision(BaseModel):
    action: str                      # "approve" | "reject"
    storage_days: int = 90           # optional storage duration when approving


@router.post("/deposit/{lot_id}/decision")
def deposit_decision(lot_id: int, body: DepositDecision, request: Request,
                     db: Session = Depends(get_db)):
    s = get_session(request)
    if not s or s["role"] != "warehouse":
        raise HTTPException(status_code=403, detail="Forbidden")

    lot = db.get(WheatLot, lot_id)
    if not lot:
        raise HTTPException(status_code=404, detail="Lot not found")

    wh = db.query(Warehouse).filter_by(id=lot.warehouse_id, operator_id=s["uid"]).first()
    if not wh:
        raise HTTPException(status_code=403, detail="Not your warehouse")

    if lot.status != "pending":
        raise HTTPException(status_code=400, detail="Already decided")

    if body.action == "approve":
        sd = max(1, min(int(body.storage_days or 90), 730))
        lot.status = "approved"
        lot.storage_days = sd
        lot.expected_exit_at = datetime.utcnow() + timedelta(days=sd)
        receipt = WarehouseReceipt(
            receipt_no=generate_receipt_no(db, wh.code),
            lot_id=lot.id,
            farmer_id=lot.farmer_id,
            warehouse_id=lot.warehouse_id,
            quantity_tons=lot.quantity_tons,
            status="active",
        )
        db.add(receipt)
        db.commit()
        db.refresh(receipt)
        return {"ok": True, "receipt_no": receipt.receipt_no,
                "receipt_id": receipt.id, "storage_days": sd,
                "expected_exit": lot.expected_exit_at.isoformat()}

    elif body.action == "reject":
        lot.status = "rejected"
        db.commit()
        return {"ok": True}

    raise HTTPException(status_code=400, detail="action must be approve or reject")


# ── Loans ──────────────────────────────────────────────────────────────────────
class LoanRequestBody(BaseModel):
    receipt_id: int
    amount_try: float


@router.post("/loan/request")
def loan_request(body: LoanRequestBody, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s or s["role"] != "farmer":
        raise HTTPException(status_code=403, detail="Forbidden")

    receipt = db.get(WarehouseReceipt, body.receipt_id)
    if not receipt or receipt.farmer_id != s["uid"]:
        raise HTTPException(status_code=404, detail="Receipt not found")
    if receipt.status != "active":
        raise HTTPException(status_code=400, detail="Receipt is not active")

    price = price_engine.get_latest()["price_try"]
    cap = max_loan_amount(receipt.quantity_tons, price)
    if body.amount_try > cap:
        raise HTTPException(status_code=400,
                            detail=f"Exceeds {int(LTV_CAP*100)}% LTV cap of ₺{cap:,.2f}")

    lr = LoanRequest(farmer_id=s["uid"], receipt_id=body.receipt_id,
                     amount_try=body.amount_try, status="open")
    db.add(lr); db.commit(); db.refresh(lr)
    return {"ok": True, "loan_request_id": lr.id}


@router.post("/loan/{request_id}/fund")
def fund_loan(request_id: int, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s or s["role"] != "lender":
        raise HTTPException(status_code=403, detail="Forbidden")

    lr = db.query(LoanRequest).filter_by(id=request_id, status="open").first()
    if not lr:
        raise HTTPException(status_code=404, detail="Open loan request not found")

    # Re-check 50% LTV at funding time
    price = price_engine.get_latest()["price_try"]
    cap = max_loan_amount(lr.receipt.quantity_tons, price)
    if lr.amount_try > cap:
        raise HTTPException(status_code=400,
                            detail=f"Live LTV exceeds {int(LTV_CAP*100)}% — max ₺{cap:,.2f}")

    principal = lr.amount_try
    total_repayment = round(principal * (1 + INTEREST_PCT), 2)

    lender = db.get(User, s["uid"])
    if lender.try_balance < principal:
        raise HTTPException(status_code=400, detail="Insufficient TRY balance")
    lender.try_balance -= principal

    farmer = db.get(User, lr.farmer_id)
    farmer.try_balance += principal

    loan = Loan(request_id=lr.id, lender_id=s["uid"],
                principal=principal, total_repayment=total_repayment, status="open")
    lr.status = "funded"
    lr.receipt.status = "pledged"
    db.add(loan); db.commit(); db.refresh(loan)
    return {"ok": True, "loan_id": loan.id, "total_repayment": total_repayment}


@router.post("/loan/{loan_id}/repay")
def repay_loan(loan_id: int, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s or s["role"] != "farmer":
        raise HTTPException(status_code=403, detail="Forbidden")

    loan = db.query(Loan).filter_by(id=loan_id, status="open").first()
    if not loan:
        raise HTTPException(status_code=404, detail="Open loan not found")
    if loan.request.farmer_id != s["uid"]:
        raise HTTPException(status_code=403, detail="Forbidden")

    farmer = db.get(User, s["uid"])
    if farmer.try_balance < loan.total_repayment:
        raise HTTPException(status_code=400, detail="Insufficient TRY balance")
    farmer.try_balance -= loan.total_repayment

    lender = db.get(User, loan.lender_id)
    lender.try_balance += loan.total_repayment

    loan.status = "repaid"
    loan.request.receipt.status = "active"
    db.commit()
    return {"ok": True}


# ── Livestock buy ─────────────────────────────────────────────────────────────
@router.post("/livestock/{id}/buy")
def buy_livestock(id: int, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s:
        raise HTTPException(status_code=403, detail="Login required")
    item = db.get(Livestock, id)
    if not item or not item.listed:
        raise HTTPException(status_code=404, detail="Not for sale")
    if item.owner_id == s["uid"]:
        raise HTTPException(status_code=400, detail="You already own this")

    buyer = db.get(User, s["uid"])
    if buyer.usd_balance < item.price_usd:
        raise HTTPException(status_code=400, detail="Insufficient USD balance")
    buyer.usd_balance -= item.price_usd

    seller = db.get(User, item.owner_id)
    seller.usd_balance += item.price_usd

    fx = price_engine.get_latest()["usd_try"]
    tax_try = round(item.price_usd * fx * TAX_RATE_VAT, 2)

    item.owner_id = buyer.id
    item.listed = False

    trade = GlobalTrade(user_id=buyer.id, side="BUY",
                        market=f"LIVESTOCK_{item.species.upper()}",
                        quantity=1.0, unit="head",
                        price_usd=item.price_usd, total_usd=item.price_usd,
                        tax_paid=False, tax_amount_try=tax_try)
    buyer.tax_owed_try += tax_try
    db.add(trade); db.commit()
    return {"ok": True, "trade_id": trade.id, "tax_owed_try": tax_try}


# ── Ranch buy ─────────────────────────────────────────────────────────────────
@router.post("/ranch/{id}/buy")
def buy_ranch(id: int, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s:
        raise HTTPException(status_code=403, detail="Login required")
    ranch = db.get(Ranch, id)
    if not ranch or not ranch.for_sale:
        raise HTTPException(status_code=404, detail="Not for sale")

    buyer = db.get(User, s["uid"])
    if buyer.usd_balance < ranch.price_usd:
        raise HTTPException(status_code=400, detail="Insufficient USD balance")
    buyer.usd_balance -= ranch.price_usd

    seller = db.get(User, ranch.owner_id)
    seller.usd_balance += ranch.price_usd

    fx = price_engine.get_latest()["usd_try"]
    tax_try = round(ranch.price_usd * fx * TAX_RATE_VAT, 2)

    ranch.owner_id = buyer.id
    ranch.for_sale = False

    trade = GlobalTrade(user_id=buyer.id, side="BUY", market="RANCH",
                        quantity=ranch.hectares, unit="ha",
                        price_usd=ranch.price_usd, total_usd=ranch.price_usd,
                        tax_paid=False, tax_amount_try=tax_try)
    buyer.tax_owed_try += tax_try
    db.add(trade); db.commit()
    return {"ok": True}


# ── Cheese buy ────────────────────────────────────────────────────────────────
class CheeseBuyBody(BaseModel):
    wheels: int = 1


@router.post("/cheese/{id}/buy")
def buy_cheese(id: int, body: CheeseBuyBody, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s:
        raise HTTPException(status_code=403, detail="Login required")
    cheese = db.get(CheeseProduct, id)
    if not cheese:
        raise HTTPException(status_code=404, detail="Not found")
    wheels = max(1, min(int(body.wheels), cheese.stock_wheels))
    if cheese.stock_wheels < wheels:
        raise HTTPException(status_code=400, detail="Insufficient stock")

    total_eur = cheese.price_eur_per_kg * cheese.wheel_kg * wheels
    fx_eur = price_engine.get_latest()["eur_try"]
    fx_usd = price_engine.get_latest()["usd_try"]
    total_usd = round(total_eur * fx_eur / fx_usd, 2)

    buyer = db.get(User, s["uid"])
    if buyer.usd_balance < total_usd:
        raise HTTPException(status_code=400, detail="Insufficient USD balance")
    buyer.usd_balance -= total_usd

    seller = db.get(User, cheese.seller_id)
    seller.usd_balance += total_usd
    cheese.stock_wheels -= wheels

    tax_try = round(total_usd * fx_usd * TAX_RATE_VAT, 2)
    trade = GlobalTrade(user_id=buyer.id, side="BUY",
                        market=f"CHEESE_{cheese.name.split()[0].upper()}",
                        quantity=cheese.wheel_kg * wheels, unit="kg",
                        price_usd=total_usd / max(1, wheels),
                        total_usd=total_usd, tax_paid=False, tax_amount_try=tax_try)
    buyer.tax_owed_try += tax_try
    db.add(trade); db.commit()
    return {"ok": True, "wheels": wheels, "total_usd": total_usd}


# ── Global commodity trade (USD) ──────────────────────────────────────────────
class GlobalTradeBody(BaseModel):
    market: str       # WHEAT_CBOT | CATTLE_LIVE
    side: str         # BUY | SELL
    quantity: float


@router.post("/global/trade")
def global_trade(body: GlobalTradeBody, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s:
        raise HTTPException(status_code=403, detail="Login required")
    if body.side not in {"BUY", "SELL"}:
        raise HTTPException(status_code=400, detail="side must be BUY or SELL")
    market = body.market.upper()
    qty = max(0.0001, float(body.quantity))
    tick = price_engine.get_latest()

    if market == "WHEAT_CBOT":
        unit_price = tick["wheat_cbot_usd"]; unit = "t"
    elif market == "CATTLE_LIVE":
        unit_price = tick["cattle_live_usd"]; unit = "head"
    else:
        raise HTTPException(status_code=400, detail="Unknown market")

    total_usd = round(unit_price * qty, 2)
    user = db.get(User, s["uid"])
    if body.side == "BUY":
        if user.usd_balance < total_usd:
            raise HTTPException(status_code=400, detail="Insufficient USD balance")
        user.usd_balance -= total_usd
    else:  # SELL credits USD
        user.usd_balance += total_usd

    fx_usd = tick["usd_try"]
    tax_try = round(total_usd * fx_usd * TAX_RATE_VAT, 2)
    user.tax_owed_try += tax_try

    trade = GlobalTrade(user_id=user.id, side=body.side, market=market,
                        quantity=qty, unit=unit, price_usd=unit_price,
                        total_usd=total_usd, tax_paid=False,
                        tax_amount_try=tax_try)
    db.add(trade); db.commit(); db.refresh(trade)
    return {"ok": True, "trade_id": trade.id, "total_usd": total_usd,
            "tax_owed_try": tax_try}


# ── Pay tax on a trade ────────────────────────────────────────────────────────
@router.post("/tax/pay/{trade_id}")
def pay_tax(trade_id: int, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s:
        raise HTTPException(status_code=403, detail="Login required")
    trade = db.get(GlobalTrade, trade_id)
    if not trade or trade.user_id != s["uid"]:
        raise HTTPException(status_code=404, detail="Trade not found")
    if trade.tax_paid:
        return {"ok": True, "already_paid": True}

    user = db.get(User, s["uid"])
    if user.try_balance < trade.tax_amount_try:
        raise HTTPException(status_code=400, detail="Insufficient TRY balance for tax")
    user.try_balance -= trade.tax_amount_try
    user.tax_owed_try = max(0.0, user.tax_owed_try - trade.tax_amount_try)
    trade.tax_paid = True

    # Generate dekont
    year = datetime.utcnow().year
    cnt = db.query(TaxReceipt).count() + 1
    dekont_no = f"DKT-{year}-{cnt:06d}"
    receipt = TaxReceipt(user_id=user.id, dekont_no=dekont_no,
                         description=f"VAT — {trade.market} {trade.side} {trade.quantity}{trade.unit}",
                         amount_try=trade.tax_amount_try,
                         related_trade_id=trade.id)
    db.add(receipt); db.commit(); db.refresh(receipt)
    return {"ok": True, "dekont_no": dekont_no}


# ── Wallet: deposit / withdraw / convert ──────────────────────────────────────
TR_BANKS = [
    "Ziraat Bankası", "İş Bankası", "Garanti BBVA", "Akbank", "Yapı Kredi",
    "QNB Finansbank", "Halkbank", "VakıfBank", "Denizbank", "Enpara",
    "TEB", "ING Türkiye",
]
FX_SPREAD = 0.005  # 0.5% spread on conversions


def _new_ref(prefix: str) -> str:
    return f"{prefix}-{secrets.token_hex(4).upper()}"


class WalletMoveBody(BaseModel):
    amount: float
    currency: str          # TRY | USD
    bank_name: str
    iban: str


@router.post("/wallet/deposit")
def wallet_deposit(body: WalletMoveBody, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s:
        raise HTTPException(403, "Login required")
    amount = round(float(body.amount), 2)
    ccy = body.currency.upper()
    if amount <= 0 or amount > 10_000_000:
        raise HTTPException(400, "amount must be between 0 and 10,000,000")
    if ccy not in {"TRY", "USD"}:
        raise HTTPException(400, "currency must be TRY or USD")
    if body.bank_name not in TR_BANKS:
        raise HTTPException(400, "Unknown TR bank")
    if not body.iban or len(body.iban) < 16:
        raise HTTPException(400, "IBAN too short")

    user = db.get(User, s["uid"])
    if ccy == "TRY":
        user.try_balance += amount
    else:
        user.usd_balance += amount

    tx = BankTransaction(
        user_id=user.id, tx_type="DEPOSIT",
        from_ccy=ccy, to_ccy=None,
        amount=amount, amount_to=None, rate_used=None,
        bank_name=body.bank_name, iban=body.iban[-4:],
        ref_no=_new_ref("DEP"), status="COMPLETED",
        note=f"Bank deposit from {body.bank_name}",
    )
    db.add(tx); db.commit(); db.refresh(tx)
    return {"ok": True, "ref_no": tx.ref_no, "new_balance":
            user.try_balance if ccy == "TRY" else user.usd_balance}


@router.post("/wallet/withdraw")
def wallet_withdraw(body: WalletMoveBody, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s:
        raise HTTPException(403, "Login required")
    amount = round(float(body.amount), 2)
    ccy = body.currency.upper()
    if amount <= 0:
        raise HTTPException(400, "amount must be > 0")
    if ccy not in {"TRY", "USD"}:
        raise HTTPException(400, "currency must be TRY or USD")
    if body.bank_name not in TR_BANKS:
        raise HTTPException(400, "Unknown TR bank")
    if not body.iban or len(body.iban) < 16:
        raise HTTPException(400, "IBAN too short")

    user = db.get(User, s["uid"])

    # Tax lien: unpaid tax_owed_try is mortgaged against TRY balance.
    if ccy == "TRY":
        free_try = user.try_balance - user.tax_owed_try
        if free_try < amount:
            raise HTTPException(400,
                f"Insufficient free TRY (tax-mortgaged ₺{user.tax_owed_try:,.2f}). "
                f"Free: ₺{free_try:,.2f}")
        user.try_balance -= amount
    else:
        if user.usd_balance < amount:
            raise HTTPException(400, f"Insufficient USD balance (${user.usd_balance:,.2f})")
        user.usd_balance -= amount

    tx = BankTransaction(
        user_id=user.id, tx_type="WITHDRAW",
        from_ccy=ccy, to_ccy=None,
        amount=amount, amount_to=None, rate_used=None,
        bank_name=body.bank_name, iban=body.iban[-4:],
        ref_no=_new_ref("WD"), status="COMPLETED",
        note=f"Withdrawal to {body.bank_name}",
    )
    db.add(tx); db.commit(); db.refresh(tx)
    return {"ok": True, "ref_no": tx.ref_no, "new_balance":
            user.try_balance if ccy == "TRY" else user.usd_balance}


class ConvertBody(BaseModel):
    from_ccy: str   # TRY | USD
    to_ccy: str     # TRY | USD
    amount: float


@router.post("/wallet/convert")
def wallet_convert(body: ConvertBody, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s:
        raise HTTPException(403, "Login required")
    fr, to = body.from_ccy.upper(), body.to_ccy.upper()
    if {fr, to} != {"TRY", "USD"}:
        raise HTTPException(400, "Only TRY↔USD supported")
    amount = round(float(body.amount), 2)
    if amount <= 0:
        raise HTTPException(400, "amount > 0")

    user = db.get(User, s["uid"])
    tick = price_engine.get_latest()
    fx_usd_try = tick["usd_try"]

    # Apply spread (always against the user — like a real desk)
    if fr == "TRY":  # selling TRY for USD: effective rate is higher (more TRY per USD)
        eff_rate = fx_usd_try * (1 + FX_SPREAD)
        if user.try_balance - user.tax_owed_try < amount:
            raise HTTPException(400, f"Insufficient free TRY (tax-mortgaged ₺{user.tax_owed_try:,.2f})")
        usd_out = round(amount / eff_rate, 2)
        user.try_balance -= amount
        user.usd_balance += usd_out
        amount_to = usd_out
        rate = eff_rate
    else:  # USD → TRY: effective rate is lower (fewer TRY per USD)
        eff_rate = fx_usd_try * (1 - FX_SPREAD)
        if user.usd_balance < amount:
            raise HTTPException(400, f"Insufficient USD (${user.usd_balance:,.2f})")
        try_out = round(amount * eff_rate, 2)
        user.usd_balance -= amount
        user.try_balance += try_out
        amount_to = try_out
        rate = eff_rate

    tx = BankTransaction(
        user_id=user.id, tx_type="CONVERT",
        from_ccy=fr, to_ccy=to,
        amount=amount, amount_to=amount_to, rate_used=rate,
        bank_name=None, iban=None,
        ref_no=_new_ref("FX"), status="COMPLETED",
        note=f"FX {fr}→{to} @ {rate:.4f} (spread {FX_SPREAD*100:.1f}%)",
    )
    db.add(tx); db.commit(); db.refresh(tx)
    return {"ok": True, "ref_no": tx.ref_no, "rate": rate,
            "amount_to": amount_to,
            "try_balance": user.try_balance, "usd_balance": user.usd_balance}


# ── Orders / Bids (limit + market, public/private) ────────────────────────────
FUNGIBLE_MARKETS = {"WHEAT_CBOT", "CATTLE_LIVE"}


def _livestock_short_check(db, user_id: int, market: str, side: str, qty: float):
    """No shorting of livestock — must own (item-specific) or have net-long
    position (fungible CATTLE_LIVE)."""
    if side != "SELL":
        return
    if market.startswith("LIVESTOCK:"):
        try:
            item_id = int(market.split(":", 1)[1])
        except ValueError:
            raise HTTPException(400, "Bad LIVESTOCK market id")
        item = db.get(Livestock, item_id)
        if not item or item.owner_id != user_id:
            raise HTTPException(400, "Cannot SELL livestock you don't own (shorting blocked)")
        return
    if market == "CATTLE_LIVE":
        bought = (db.query(GlobalTrade)
                    .filter(GlobalTrade.user_id == user_id,
                            GlobalTrade.market == "CATTLE_LIVE",
                            GlobalTrade.side == "BUY").all())
        sold = (db.query(GlobalTrade)
                  .filter(GlobalTrade.user_id == user_id,
                          GlobalTrade.market == "CATTLE_LIVE",
                          GlobalTrade.side == "SELL").all())
        net = sum(t.quantity for t in bought) - sum(t.quantity for t in sold)
        if net < qty:
            raise HTTPException(400,
                f"Cannot SELL {qty} head — your net CATTLE_LIVE long position is {net:.2f}. Shorting livestock is blocked.")


class OrderBody(BaseModel):
    market: str               # WHEAT_CBOT | CATTLE_LIVE | LIVESTOCK:<id> | RANCH:<id> | CHEESE:<id>
    side: str                 # BUY | SELL
    order_type: str           # MARKET | LIMIT
    quantity: float = 1.0
    limit_price_usd: float | None = None
    visibility: str = "PUBLIC"  # PUBLIC | PRIVATE
    note: str | None = None


@router.post("/order")
def place_order(body: OrderBody, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s:
        raise HTTPException(status_code=403, detail="Login required")
    side = body.side.upper()
    otype = body.order_type.upper()
    vis = body.visibility.upper()
    market = body.market.strip().upper()
    if side not in {"BUY", "SELL"}:
        raise HTTPException(400, "side must be BUY or SELL")
    if otype not in {"MARKET", "LIMIT"}:
        raise HTTPException(400, "order_type must be MARKET or LIMIT")
    if vis not in {"PUBLIC", "PRIVATE"}:
        vis = "PUBLIC"
    if otype == "LIMIT" and (not body.limit_price_usd or body.limit_price_usd <= 0):
        raise HTTPException(400, "LIMIT order requires limit_price_usd > 0")
    qty = max(0.0001, float(body.quantity))

    # Determine unit
    unit = "unit"
    if market == "WHEAT_CBOT":  unit = "t"
    elif market == "CATTLE_LIVE": unit = "head"
    elif market.startswith("LIVESTOCK:"): unit = "head"
    elif market.startswith("CHEESE:"):    unit = "wheels"
    elif market.startswith("RANCH:"):     unit = "ranch"

    # No shorting livestock (enforce ownership / net-long position)
    _livestock_short_check(db, s["uid"], market, side, qty)

    # MARKET orders → execute immediately at current spot
    if otype == "MARKET":
        if market not in FUNGIBLE_MARKETS:
            raise HTTPException(400, "MARKET order only valid on fungible commodities (use buy endpoints for items)")
        tick = price_engine.get_latest()
        spot = tick["wheat_cbot_usd"] if market == "WHEAT_CBOT" else tick["cattle_live_usd"]
        total_usd = round(spot * qty, 2)
        user = db.get(User, s["uid"])
        if side == "BUY":
            if user.usd_balance < total_usd:
                raise HTTPException(400, "Insufficient USD balance")
            user.usd_balance -= total_usd
        else:
            user.usd_balance += total_usd
        fx_usd = tick["usd_try"]
        tax_try = round(total_usd * fx_usd * TAX_RATE_VAT, 2)
        user.tax_owed_try += tax_try
        trade = GlobalTrade(user_id=user.id, side=side, market=market,
                            quantity=qty, unit=unit, price_usd=spot,
                            total_usd=total_usd, tax_paid=False,
                            tax_amount_try=tax_try)
        db.add(trade)
        # Record a filled MARKET order for history
        o = Order(user_id=user.id, market=market, side=side,
                  order_type="MARKET", quantity=qty, unit=unit,
                  limit_price_usd=None, visibility="PRIVATE",
                  status="FILLED", filled_price_usd=spot,
                  filled_at=datetime.utcnow(), note=body.note)
        db.add(o); db.commit(); db.refresh(o)
        return {"ok": True, "filled": True, "order_id": o.id,
                "price_usd": spot, "total_usd": total_usd,
                "tax_owed_try": tax_try}

    # LIMIT order → just record, matcher fills on next crossing tick
    o = Order(user_id=s["uid"], market=market, side=side,
              order_type="LIMIT", quantity=qty, unit=unit,
              limit_price_usd=float(body.limit_price_usd),
              visibility=vis, status="OPEN",
              note=body.note)
    db.add(o); db.commit(); db.refresh(o)
    return {"ok": True, "filled": False, "order_id": o.id}


@router.post("/order/{order_id}/cancel")
def cancel_order(order_id: int, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s:
        raise HTTPException(status_code=403, detail="Login required")
    o = db.get(Order, order_id)
    if not o or o.user_id != s["uid"]:
        raise HTTPException(status_code=404, detail="Order not found")
    if o.status != "OPEN":
        raise HTTPException(status_code=400, detail=f"Order already {o.status}")
    o.status = "CANCELLED"
    db.commit()
    return {"ok": True}


@router.get("/orders")
def list_orders(market: str | None = None, request: Request = None, db: Session = Depends(get_db)):
    """Return open orders for the order book.

    Visibility rule:
    - Always include the caller's own orders (regardless of visibility).
    - Include other users' orders only if visibility = PUBLIC.
    """
    s = get_session(request) if request else None
    uid = s["uid"] if s else None

    q = db.query(Order).filter(Order.status == "OPEN", Order.order_type == "LIMIT")
    if market:
        q = q.filter(Order.market == market.upper())
    rows = q.order_by(Order.limit_price_usd.desc()).all()

    out_bids, out_asks = [], []
    for o in rows:
        is_mine = (uid is not None and o.user_id == uid)
        if not is_mine and o.visibility != "PUBLIC":
            continue
        bucket = out_bids if o.side == "BUY" else out_asks
        bucket.append({
            "id": o.id,
            "side": o.side,
            "qty": o.quantity,
            "unit": o.unit,
            "limit_price_usd": o.limit_price_usd,
            "market": o.market,
            "visibility": o.visibility,
            "mine": is_mine,
            "user_name": o.user.name if is_mine or o.visibility == "PUBLIC" else None,
            "created_at": o.created_at.isoformat(),
        })

    out_bids.sort(key=lambda r: r["limit_price_usd"], reverse=True)
    out_asks.sort(key=lambda r: r["limit_price_usd"])
    return {"bids": out_bids, "asks": out_asks}


# ── KYC verify (mock facial recognition) ──────────────────────────────────────
class KycBody(BaseModel):
    kyc_id_no: str
    face_ok: bool = True


@router.post("/kyc/verify")
def kyc_verify(body: KycBody, request: Request, db: Session = Depends(get_db)):
    s = get_session(request)
    if not s:
        raise HTTPException(status_code=403, detail="Login required")
    u = db.get(User, s["uid"])
    if not body.kyc_id_no or len(body.kyc_id_no) < 6:
        raise HTTPException(status_code=400, detail="Invalid ID number")
    u.kyc_id_no = body.kyc_id_no
    u.kyc_face_ok = bool(body.face_ok)
    u.kyc_status = "verified" if body.face_ok else "pending"
    u.kyc_verified_at = datetime.utcnow() if u.kyc_status == "verified" else None
    db.commit()
    return {"ok": True, "kyc_status": u.kyc_status}
