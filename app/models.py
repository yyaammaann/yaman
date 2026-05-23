from __future__ import annotations
from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy import String, Float, DateTime, ForeignKey, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base


# ── Users ──────────────────────────────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20))    # farmer | warehouse | lender | trader
    name: Mapped[str] = mapped_column(String(120))

    # Product specialization (farmers / warehouses)
    # wheat | cattle | sheep | cheese | mixed
    product_focus: Mapped[str] = mapped_column(String(20), default="mixed")
    country: Mapped[str] = mapped_column(String(40), default="TR")

    # Balances
    try_balance: Mapped[float] = mapped_column(Float, default=0.0)
    usd_balance: Mapped[float] = mapped_column(Float, default=0.0)

    # KYC
    kyc_status: Mapped[str] = mapped_column(String(20), default="none")  # none | pending | verified
    kyc_id_no: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    kyc_face_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    kyc_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Tax
    tax_owed_try: Mapped[float] = mapped_column(Float, default=0.0)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# ── Warehouses ────────────────────────────────────────────────────────────────
class Warehouse(Base):
    __tablename__ = "warehouses"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    operator_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    location: Mapped[str] = mapped_column(String(120))
    code: Mapped[str] = mapped_column(String(10), default="XX")

    capacity_tons: Mapped[float] = mapped_column(Float, default=1000.0)
    # wheat | cattle | cheese | mixed
    product_type: Mapped[str] = mapped_column(String(20), default="wheat")

    operator: Mapped["User"] = relationship("User", foreign_keys=[operator_id])


# ── Wheat / Commodity lots ────────────────────────────────────────────────────
class WheatLot(Base):
    __tablename__ = "wheat_lots"

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouses.id"))
    quantity_tons: Mapped[float] = mapped_column(Float)
    grade: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending/approved/rejected
    # wheat | cattle | sheep | cheese
    product_type: Mapped[str] = mapped_column(String(20), default="wheat")

    storage_days: Mapped[int] = mapped_column(Integer, default=90)
    expected_exit_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    farmer: Mapped["User"] = relationship("User", foreign_keys=[farmer_id])
    warehouse: Mapped["Warehouse"] = relationship("Warehouse")
    receipt: Mapped[Optional["WarehouseReceipt"]] = relationship(
        "WarehouseReceipt", back_populates="lot", uselist=False
    )


# ── ELÜS receipts ─────────────────────────────────────────────────────────────
class WarehouseReceipt(Base):
    __tablename__ = "warehouse_receipts"

    id: Mapped[int] = mapped_column(primary_key=True)
    receipt_no: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    lot_id: Mapped[int] = mapped_column(ForeignKey("wheat_lots.id"), unique=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("warehouses.id"))
    quantity_tons: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), default="active")  # active/pledged/redeemed
    issued_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    lot: Mapped["WheatLot"] = relationship("WheatLot", back_populates="receipt")
    farmer: Mapped["User"] = relationship("User", foreign_keys=[farmer_id])
    warehouse: Mapped["Warehouse"] = relationship("Warehouse", foreign_keys=[warehouse_id])
    loan_requests: Mapped[List["LoanRequest"]] = relationship(
        "LoanRequest", back_populates="receipt"
    )


# ── Loans ─────────────────────────────────────────────────────────────────────
class LoanRequest(Base):
    __tablename__ = "loan_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    receipt_id: Mapped[int] = mapped_column(ForeignKey("warehouse_receipts.id"))
    amount_try: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), default="open")  # open/funded/rejected
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    farmer: Mapped["User"] = relationship("User", foreign_keys=[farmer_id])
    receipt: Mapped["WarehouseReceipt"] = relationship(
        "WarehouseReceipt", back_populates="loan_requests"
    )
    loan: Mapped[Optional["Loan"]] = relationship(
        "Loan", back_populates="request", uselist=False
    )


class Loan(Base):
    __tablename__ = "loans"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("loan_requests.id"), unique=True)
    lender_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    principal: Mapped[float] = mapped_column(Float)
    total_repayment: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), default="open")  # open/repaid
    funded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    request: Mapped["LoanRequest"] = relationship("LoanRequest", back_populates="loan")
    lender: Mapped["User"] = relationship("User", foreign_keys=[lender_id])


# ── Live wheat price ticks (TRY/ton) ──────────────────────────────────────────
class IndexTick(Base):
    __tablename__ = "index_ticks"

    id: Mapped[int] = mapped_column(primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    price_try: Mapped[float] = mapped_column(Float)
    component_tmo_ref: Mapped[float] = mapped_column(Float)
    component_cbot_try: Mapped[float] = mapped_column(Float)


# ── Livestock (cows, sheep) ───────────────────────────────────────────────────
class Livestock(Base):
    __tablename__ = "livestock"

    id: Mapped[int] = mapped_column(primary_key=True)
    species: Mapped[str] = mapped_column(String(20))      # cow | sheep
    breed: Mapped[str] = mapped_column(String(80))
    age_months: Mapped[int] = mapped_column(Integer, default=12)
    weight_kg: Mapped[float] = mapped_column(Float, default=500.0)

    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    ranch_id: Mapped[Optional[int]] = mapped_column(ForeignKey("ranches.id"), nullable=True)

    price_usd: Mapped[float] = mapped_column(Float)        # ask price in USD
    listed: Mapped[bool] = mapped_column(Boolean, default=True)
    country: Mapped[str] = mapped_column(String(40), default="TR")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    owner: Mapped["User"] = relationship("User", foreign_keys=[owner_id])
    ranch: Mapped[Optional["Ranch"]] = relationship("Ranch", foreign_keys=[ranch_id])


# ── Ranches (cattle ranches for sale) ─────────────────────────────────────────
class Ranch(Base):
    __tablename__ = "ranches"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    country: Mapped[str] = mapped_column(String(40), default="TR")
    region: Mapped[str] = mapped_column(String(80), default="")
    hectares: Mapped[float] = mapped_column(Float, default=10.0)
    head_capacity: Mapped[int] = mapped_column(Integer, default=100)
    price_usd: Mapped[float] = mapped_column(Float)
    for_sale: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    owner: Mapped["User"] = relationship("User", foreign_keys=[owner_id])


# ── Italian cheese market ─────────────────────────────────────────────────────
class CheeseProduct(Base):
    __tablename__ = "cheese_products"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))        # Parmigiano Reggiano, Pecorino, Mozzarella…
    region: Mapped[str] = mapped_column(String(80))       # Emilia-Romagna, Lazio…
    aged_months: Mapped[int] = mapped_column(Integer, default=12)
    wheel_kg: Mapped[float] = mapped_column(Float, default=38.0)
    seller_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    price_eur_per_kg: Mapped[float] = mapped_column(Float)
    stock_wheels: Mapped[int] = mapped_column(Integer, default=10)
    dop_certified: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    seller: Mapped["User"] = relationship("User", foreign_keys=[seller_id])


# ── Global commodity trades (USD) ─────────────────────────────────────────────
class GlobalTrade(Base):
    __tablename__ = "global_trades"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    side: Mapped[str] = mapped_column(String(4))           # BUY | SELL
    market: Mapped[str] = mapped_column(String(40))        # WHEAT_CBOT, CATTLE_LIVE, CHEESE_PARM…
    quantity: Mapped[float] = mapped_column(Float)         # tons / head / kg
    unit: Mapped[str] = mapped_column(String(10))          # t | head | kg
    price_usd: Mapped[float] = mapped_column(Float)        # per unit
    total_usd: Mapped[float] = mapped_column(Float)
    tax_paid: Mapped[bool] = mapped_column(Boolean, default=False)
    tax_amount_try: Mapped[float] = mapped_column(Float, default=0.0)
    executed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])


# ── Orders / Bids (limit + market, public/private visibility) ─────────────────
class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    # market: fungible (WHEAT_CBOT, CATTLE_LIVE) or item-specific
    # (LIVESTOCK:42, RANCH:7, CHEESE:3)
    market: Mapped[str] = mapped_column(String(40), index=True)
    side: Mapped[str] = mapped_column(String(4))             # BUY | SELL
    order_type: Mapped[str] = mapped_column(String(8))       # MARKET | LIMIT

    quantity: Mapped[float] = mapped_column(Float, default=1.0)
    unit: Mapped[str] = mapped_column(String(10), default="unit")  # t | head | kg | unit

    # null for MARKET orders. Price denominated in USD for global / items
    limit_price_usd: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    visibility: Mapped[str] = mapped_column(String(8), default="PUBLIC")  # PUBLIC | PRIVATE
    status: Mapped[str] = mapped_column(String(10), default="OPEN")       # OPEN | FILLED | CANCELLED | EXPIRED

    filled_price_usd: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    filled_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    note: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])


# ── Wallet — bank deposits, withdrawals, FX conversions ───────────────────────
class BankTransaction(Base):
    __tablename__ = "bank_transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    # DEPOSIT (bank → app) | WITHDRAW (app → bank) | CONVERT (TRY↔USD)
    tx_type: Mapped[str] = mapped_column(String(10))

    # Currency moved. For CONVERT: from_ccy=source (TRY or USD), to_ccy=target,
    # amount=source amount, amount_to=target amount.
    from_ccy: Mapped[str] = mapped_column(String(4))        # TRY | USD
    to_ccy: Mapped[Optional[str]] = mapped_column(String(4), nullable=True)
    amount: Mapped[float] = mapped_column(Float)
    amount_to: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    rate_used: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # for CONVERT

    bank_name: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    iban: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    ref_no: Mapped[str] = mapped_column(String(40), unique=True, index=True)

    status: Mapped[str] = mapped_column(String(12), default="COMPLETED")  # COMPLETED | PENDING | FAILED
    note: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])


# ── Tax receipts / dekontlar ──────────────────────────────────────────────────
class TaxReceipt(Base):
    __tablename__ = "tax_receipts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    dekont_no: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    description: Mapped[str] = mapped_column(String(200))
    amount_try: Mapped[float] = mapped_column(Float)
    related_trade_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("global_trades.id"), nullable=True
    )
    paid_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
    trade: Mapped[Optional["GlobalTrade"]] = relationship(
        "GlobalTrade", foreign_keys=[related_trade_id]
    )
