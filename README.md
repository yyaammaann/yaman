# YAMAN — Bread-Wheat Index & ELÜS Exchange

A farmer-first MVP for trading and collateralizing **bread wheat** against a synthetic regional index (YAMAN-TR, TMO-style). Farmers deposit grain into accredited warehouses, get an electronic warehouse receipt (ELÜS), and pledge that receipt for credit — without going to the *tefeci*.

## Stack

- **Backend**: FastAPI + SQLAlchemy 2 + SQLite
- **Frontend**: Server-rendered Jinja templates + plain JS, Tailwind & Chart.js via CDN
- **Live price**: in-process random-walk engine, fanned out over SSE (`/api/price/stream`)
- **Auth**: bcrypt + signed session cookie (`itsdangerous`)
- **i18n**: 12 languages — English, Türkçe, 中文, Русский, हिन्दी, Français, Deutsch, Українська, Español, العربية, فارسی, اردو. RTL handled for Arabic / Persian / Urdu. Translations live in `app/i18n.py`; the selector posts to `/lang/<code>` and stores a cookie. Turkish uses native domain terms (ELÜS, TMO, KTO, tefeci, rehinli, parti, ekspertiz). Chinese uses 仓单 (cāngdān) as the standard term for warehouse receipt.

No build step, no Node, no Docker. One `pip install`, one `uvicorn` command.

## Run

```bash
cd YAMAN
.venv/bin/pip install -r requirements.txt   # already done if you set up the venv
./run.sh                                     # http://127.0.0.1:8000
```

The DB seeds itself on first start. Password for every demo account is `demo`.

| Role | Email | Notes |
|---|---|---|
| Farmer | `ahmet@yaman.tr` | Has a pledged receipt + open loan request |
| Farmer | `fatma@yaman.tr` | Has a pending deposit at Edirne |
| Farmer | `mehmet@yaman.tr` | Has an active receipt, no loan yet |
| Warehouse | `konya.silos@yaman.tr` | Operates Konya Merkez Silo |
| Warehouse | `edirne.silos@yaman.tr` | Operates Edirne Sınır Silo |
| Lender | `bank.zir@yaman.tr` | ₺5M capital |
| Lender | `coop.anatolia@yaman.tr` | ₺1.2M capital |

## Demo loop

1. Sign in as **Fatma** → no receipts yet (her lot is pending warehouse approval).
2. Sign out, sign in as **Edirne warehouse** → approve Fatma's lot → ELÜS is minted.
3. Sign in as **Fatma** → her new receipt is now Active. Request credit (≤70% LTV).
4. Sign in as **Zir Tarım Kredi (lender)** → fund the request. Principal moves to Fatma; total repayment is locked at funding time.
5. Sign in as **Fatma** → open the loan → repay in full → receipt returns to Active.

## Layout

```
app/
  main.py        FastAPI app, lifespan starts the price engine and seeds the DB
  config.py      DB path, secret, LTV cap, tick interval
  db.py          SQLAlchemy engine + session factory
  models.py      User, Warehouse, WheatLot, WarehouseReceipt, LoanRequest, Loan, IndexTick
  prices.py      PriceEngine — TMO + CBOT-eq components blended 60/40, broadcast over SSE
  auth.py        bcrypt + signed session helpers
  utils.py       market-value math, ELÜS receipt-no generator
  seed.py        Demo accounts, warehouses, lots, one issued receipt + one open loan
  routes/
    auth.py      /login, /logout
    pages.py     /, /dashboard, /farmer, /warehouse, /lender, /receipts/{id}, /loans/{id}
    api.py       /api/price{,/history,/stream}, deposit/decision, loan request/fund/repay
templates/       base, index, login, farmer, warehouse, lender, receipt, loan, 404
static/          app.js (SSE client + Chart.js wiring), style.css
```

## Plugging in a real index

`PriceEngine` exposes a tick contract `{ timestamp, price_try, component_tmo_ref, component_cbot_try }`. Replace `_step()` with a real fetch (Polygon for CBOT ZW, TMO reference scraping, FX adjustment) and everything downstream — the ticker, the chart, the live receipt valuation — keeps working unchanged.

## Not in this MVP (deliberate)

- Real trading (buy/sell of receipts on a secondary market) — read-only valuation only
- KYC, tax accounting, withholding
- Receipt fractionalization / partial loans
- Margin calls when LTV crosses thresholds intraday
- WebSocket order book / matching engine

These are natural follow-ups once the farmer-credit half feels right.
