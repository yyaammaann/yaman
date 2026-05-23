"""Limit-order matching for global commodity markets.

Called on every price tick. Scans OPEN LIMIT orders for fungible markets
(WHEAT_CBOT, CATTLE_LIVE) and fills any whose limit price has been crossed.
Item-specific markets (LIVESTOCK:id, RANCH:id, CHEESE:id) use a
bid-acceptance flow instead and are handled by the seller via API.
"""
from __future__ import annotations
from datetime import datetime
from typing import Dict

from app.db import SessionLocal
from app.models import Order, User, GlobalTrade
from app.config import TAX_RATE_VAT


FUNGIBLE_MARKET_FIELD = {
    "WHEAT_CBOT":  ("wheat_cbot_usd",   "t"),
    "CATTLE_LIVE": ("cattle_live_usd",  "head"),
}


def match_orders_on_tick(tick: dict) -> int:
    """Fill any limit orders whose price condition is satisfied by `tick`.

    Returns the number of orders filled.
    """
    db = SessionLocal()
    filled_count = 0
    try:
        open_orders = (
            db.query(Order)
              .filter(Order.status == "OPEN",
                      Order.order_type == "LIMIT",
                      Order.market.in_(FUNGIBLE_MARKET_FIELD.keys()))
              .all()
        )
        for o in open_orders:
            field, _unit = FUNGIBLE_MARKET_FIELD[o.market]
            spot = tick.get(field)
            if spot is None:
                continue

            crossed = (
                (o.side == "BUY"  and o.limit_price_usd is not None and spot <= o.limit_price_usd) or
                (o.side == "SELL" and o.limit_price_usd is not None and spot >= o.limit_price_usd)
            )
            if not crossed:
                continue

            user = db.get(User, o.user_id)
            total_usd = round(spot * o.quantity, 2)

            if o.side == "BUY":
                if user.usd_balance < total_usd:
                    o.status = "CANCELLED"
                    o.note = "Insufficient USD balance at fill time"
                    o.filled_at = datetime.utcnow()
                    continue
                user.usd_balance -= total_usd
            else:  # SELL
                user.usd_balance += total_usd

            fx_usd = tick.get("usd_try", 0.0)
            tax_try = round(total_usd * fx_usd * TAX_RATE_VAT, 2)
            user.tax_owed_try += tax_try

            trade = GlobalTrade(
                user_id=user.id, side=o.side, market=o.market,
                quantity=o.quantity, unit=o.unit,
                price_usd=spot, total_usd=total_usd,
                tax_paid=False, tax_amount_try=tax_try,
            )
            db.add(trade)

            o.status = "FILLED"
            o.filled_price_usd = spot
            o.filled_at = datetime.utcnow()
            filled_count += 1

        if filled_count:
            db.commit()
        return filled_count
    except Exception as exc:
        db.rollback()
        print(f"[YAMAN] matching error: {exc}")
        return 0
    finally:
        db.close()
