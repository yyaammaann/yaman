from datetime import datetime
from sqlalchemy.orm import Session
from app.config import LTV_CAP


def market_value(quantity_tons: float, price_try: float) -> float:
    return round(quantity_tons * price_try, 2)


def max_loan_amount(quantity_tons: float, price_try: float) -> float:
    return round(quantity_tons * price_try * LTV_CAP, 2)


def generate_receipt_no(db: Session, warehouse_code: str) -> str:
    from app.models import WarehouseReceipt
    year = datetime.utcnow().year
    prefix = f"ELÜS-{year}-{warehouse_code}-"
    count = db.query(WarehouseReceipt).filter(
        WarehouseReceipt.receipt_no.like(f"{prefix}%")
    ).count()
    return f"{prefix}{count + 1:04d}"


def fmt_try(amount: float) -> str:
    return f"₺{amount:,.2f}"
