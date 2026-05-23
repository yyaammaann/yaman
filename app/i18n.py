"""12-language translation dict.
EN holds the source-of-truth keys; missing keys in any other language are
back-filled from EN automatically at module load time."""
from __future__ import annotations
from typing import Dict
from fastapi import Request
from app.config import LANG_COOKIE

RTL_LANGS = {"ar", "fa", "ur"}

LANG_NAMES: Dict[str, str] = {
    "en": "English", "tr": "Türkçe", "zh": "中文", "ru": "Русский",
    "hi": "हिन्दी", "fr": "Français", "de": "Deutsch", "uk": "Українська",
    "es": "Español", "ar": "العربية", "fa": "فارسی", "ur": "اردو",
}


# ── English (source of truth — every key must exist here) ────────────────────
_EN = {
    "rtl": False, "lang_name": "English",
    "login": "Login", "logout": "Logout", "email": "Email",
    "password": "Password", "submit": "Submit",
    "register": "Register", "create_account": "Create Account",

    # Roles
    "farmer": "Producer", "warehouse": "Warehouse", "lender": "Lender",
    "trader": "Trader",

    # Dashboards
    "farmer_dashboard": "My Portfolio",          # renamed from Farmer Dashboard
    "warehouse_dashboard": "Warehouse Console",
    "lender_dashboard": "Lender Desk",

    # General
    "receipts": "ELÜS Receipts", "loans": "Loans",
    "price_label": "Price", "quantity_label": "Quantity (tons)",
    "status": "Status", "grade": "Grade / Breed", "location": "Location", "name": "Name",
    "country": "Country",

    # Lot/receipt status
    "pending": "Pending", "approved": "Approved", "rejected": "Rejected",
    "active": "Active", "pledged": "Pledged", "redeemed": "Redeemed",
    "open": "Open", "funded": "Funded", "repaid": "Repaid",

    # Actions
    "approve": "Approve", "reject": "Reject", "fund": "Fund", "repay": "Repay",
    "request_loan": "Request Loan", "amount": "Amount (₺)",
    "buy": "Buy", "sell": "Sell", "trade": "Trade",
    "pay_tax": "Pay Tax",

    # Pricing & market
    "market_value": "Market Value", "live_price": "Live Price",
    "wheat_index": "Bread-Wheat Index", "tmo_ref": "TMO Reference",
    "cbot_equiv": "CBOT Equivalent",

    # Receipts / loans
    "receipt_no": "Receipt No.", "issued_at": "Issued",
    "funded_at": "Funded", "created_at": "Created",
    "principal": "Principal", "total_repayment": "Total Repayment",

    # Hero / landing
    "welcome": "Welcome to YAMAN",
    "tagline": "Commodity exchange · ELÜS receipts · livestock · global wheat · Italian cheese",

    # Tables
    "pending_lots": "Pending Lots", "issued_receipts": "Issued Receipts",
    "open_requests": "Open Requests", "portfolio": "Portfolio",
    "wheat_lots": "Lots", "warehouse_receipts": "Warehouse Receipts",
    "loan_requests": "Loan Requests",

    "no_data": "No data available",

    # LTV / errors / misc
    "ltv_error": "Amount exceeds the 50% LTV cap",
    "invalid_credentials": "Invalid email or password",
    "language": "Language", "role": "Role",
    "max_loan": "Max Loan (50% LTV)", "lender_name": "Lender",
    "farmer_name": "Producer", "per_ton": "₺/ton",

    "not_found": "Page Not Found",
    "not_found_msg": "The page you are looking for does not exist.",
    "go_home": "Go Home", "receipt_detail": "Receipt Detail",
    "loan_detail": "Loan Detail", "deposit": "Deposit", "decision": "Decision",
    "interest": "5% interest", "days": "days",
    "cta_login": "Sign In", "cta_dashboard": "Open Dashboard",
    "cta_register": "Create Account",
    "how_farmers": "Producers deposit grain or livestock and receive ELÜS receipts as digital proof of ownership.",
    "how_warehouses": "Licensed warehouses inspect goods, approve storage with a duration, and issue ELÜS receipts.",
    "how_lenders": "Lenders fund collateralised loans against pledged receipts at up to 50% LTV.",

    # Navigation
    "nav_home": "Home", "nav_portfolio": "Portfolio", "nav_warehouse": "Warehouse",
    "nav_lender": "Lending", "nav_livestock": "Livestock", "nav_ranches": "Ranches",
    "nav_cheese": "Cheese (IT)", "nav_global": "Global Market",
    "nav_tax": "Tax", "nav_profile": "Profile",

    # Capacity / storage
    "capacity": "Capacity", "free_capacity": "Free", "used_capacity": "Used",
    "free_pct": "Free %", "after_decision": "After decision",
    "storage_days": "Storage days", "expected_exit": "Expected exit",
    "days_remaining": "Days remaining",
    "warehouse_type": "Warehouse type",

    # Product types
    "product_focus": "Product focus", "product_type": "Product",
    "p_wheat": "Wheat", "p_cattle": "Cattle", "p_sheep": "Sheep",
    "p_cheese": "Cheese", "p_mixed": "Mixed",

    # Balances / FX
    "balance": "Balance", "try_balance": "TRY Balance",
    "usd_balance": "USD Balance",
    "available_balance": "Available", "mortgaged_balance": "On hold (tax lien)",
    "fx_usd_try": "USD/TRY", "fx_eur_try": "EUR/TRY",

    # KYC
    "kyc": "KYC", "kyc_status": "KYC Status",
    "kyc_none": "Not started", "kyc_pending": "Pending review",
    "kyc_verified": "Verified",
    "kyc_id_no": "National ID No.",
    "kyc_face_check": "Facial recognition check",
    "kyc_face_simulated": "Simulated — webcam preview placeholder",
    "kyc_upload_id": "Upload ID document",
    "kyc_capture_face": "Capture face photo",

    # Tax
    "tax": "Tax", "tax_owed": "Tax owed", "tax_paid": "Tax paid",
    "tax_unpaid": "Tax unpaid",
    "tax_dekont": "Dekont", "dekont_no": "Dekont No.",
    "tax_receipts": "Tax Receipts (Dekontlar)",
    "tax_warning_mortgage": "Unpaid tax is held against your TRY balance as a lien.",

    # Livestock
    "livestock": "Livestock Market",
    "species": "Species", "breed": "Breed",
    "age_months": "Age (months)", "weight_kg": "Weight (kg)",
    "cow": "Cow", "sheep": "Sheep",
    "price_usd": "Price (USD)",

    # Ranches
    "ranches": "Cattle Ranches",
    "hectares": "Hectares", "head_capacity": "Head capacity",
    "for_sale": "For sale", "ranch_name": "Ranch",

    # Cheese
    "cheese": "Italian Cheese Market",
    "cheese_dop": "DOP certified",
    "aged_months": "Aged (months)", "wheel_kg": "Wheel (kg)",
    "price_eur_kg": "Price (EUR/kg)",
    "stock_wheels": "Stock (wheels)",
    "region": "Region",

    # Global market
    "global_market": "Global Commodity Market",
    "global_wheat": "Wheat — CBOT (USD/ton)",
    "global_cattle": "Cattle — Live (USD/head)",
    "global_cheese": "Cheese — Parmigiano (EUR/kg)",
    "trade_in_usd": "All settlement in USD",

    # Forms / misc
    "summary": "Summary", "details": "Details",
    "actions": "Actions", "history": "History",
    "total": "Total", "subtotal": "Subtotal",
    "vat_18": "VAT 18%",
    "ltv_50_warning": "Loans are capped at 50% LTV of live market value.",
    "stored_for": "Stored for", "stored_by": "Stored by",
    "remaining_after": "Remaining after this",
    "tons_short": "t",
    "occupants": "Occupants",
    "who_stores_what": "Who stores what",

    # Wallet
    "wallet": "Wallet", "nav_wallet": "Wallet",
    "deposit": "Deposit", "withdraw": "Withdraw", "convert": "Convert",
    "deposit_money": "Deposit money", "withdraw_money": "Withdraw money",
    "convert_currency": "Convert currency",
    "bank": "Bank", "iban": "IBAN",
    "reference_no": "Reference",
    "transactions": "Transactions",
    "no_short_livestock": "Shorting livestock is not allowed — you must own to sell.",
    "fx_spread_note": "Mid-market rate ± 0.5% spread applies.",
    "tagline_simple": "Buy & sell crops, livestock, cheese — in TRY or USD.",
    "tagline_one_line": "One platform for ELÜS, loans, livestock, cheese, global wheat.",
}


# ── Turkish (full) ────────────────────────────────────────────────────────────
_TR = {
    "rtl": False, "lang_name": "Türkçe",
    "login": "Giriş", "logout": "Çıkış", "email": "E-posta",
    "password": "Şifre", "submit": "Gönder",
    "register": "Kayıt Ol", "create_account": "Hesap Oluştur",

    "farmer": "Üretici", "warehouse": "Depo", "lender": "Finansör",
    "trader": "Trader",

    "farmer_dashboard": "Portföyüm",
    "warehouse_dashboard": "Depo Konsolu",
    "lender_dashboard": "Finansör Masası",

    "receipts": "ELÜS", "loans": "Krediler",
    "price_label": "Fiyat", "quantity_label": "Miktar (ton)",
    "status": "Durum", "grade": "Sınıf / Cins",
    "location": "Konum", "name": "Ad Soyad",
    "country": "Ülke",

    "pending": "Beklemede", "approved": "Onaylandı", "rejected": "Reddedildi",
    "active": "Aktif", "pledged": "Rehinli", "redeemed": "İptal",
    "open": "Açık", "funded": "Finanse Edildi", "repaid": "Geri Ödendi",

    "approve": "Onayla", "reject": "Reddet", "fund": "Finanse Et", "repay": "Geri Öde",
    "request_loan": "Kredi Talep Et", "amount": "Tutar (₺)",
    "buy": "Al", "sell": "Sat", "trade": "İşlem",
    "pay_tax": "Vergiyi Öde",

    "market_value": "Piyasa Değeri", "live_price": "Canlı Fiyat",
    "wheat_index": "Ekmeklik Buğday Endeksi",
    "tmo_ref": "TMO Referans", "cbot_equiv": "KTO Eşdeğeri (CBOT)",

    "receipt_no": "ELÜS No", "issued_at": "Düzenlendi",
    "funded_at": "Finansman Tarihi", "created_at": "Oluşturma",
    "principal": "Anapara", "total_repayment": "Toplam Geri Ödeme",

    "welcome": "YAMAN'a Hoş Geldiniz",
    "tagline": "Emtia borsası · ELÜS senetler · canlı hayvan · global buğday · İtalyan peyniri",

    "pending_lots": "Bekleyen Partiler", "issued_receipts": "Düzenlenen ELÜS'ler",
    "open_requests": "Açık Talepler", "portfolio": "Portföy",
    "wheat_lots": "Partiler",
    "warehouse_receipts": "Elektronik Ürün Senetleri (ELÜS)",
    "loan_requests": "Kredi Talepleri",

    "no_data": "Veri bulunamadı",
    "ltv_error": "%50 LTV sınırını aşıyor",
    "invalid_credentials": "Geçersiz e-posta veya şifre",
    "language": "Dil", "role": "Rol",
    "max_loan": "Maks. Kredi (%50 LTV)", "lender_name": "Finansör",
    "farmer_name": "Üretici", "per_ton": "₺/ton",

    "not_found": "Sayfa Bulunamadı",
    "not_found_msg": "Aradığınız sayfa mevcut değil.",
    "go_home": "Ana Sayfaya Dön", "receipt_detail": "ELÜS Detayı",
    "loan_detail": "Kredi Detayı", "deposit": "Tevdi", "decision": "Karar",
    "interest": "%5 faiz", "days": "gün",
    "cta_login": "Giriş Yap", "cta_dashboard": "Panele Git",
    "cta_register": "Hesap Aç",
    "how_farmers": "Üreticiler buğday veya canlı hayvan teslim eder, dijital mülkiyet belgesi olarak ELÜS alır.",
    "how_warehouses": "Lisanslı depolar malı ekspertiz eder, depolama süresiyle onaylar ve ELÜS düzenler.",
    "how_lenders": "Finansörler rehinli ELÜS karşılığında %50'ye kadar LTV oranında kredi verir.",

    "nav_home": "Ana Sayfa", "nav_portfolio": "Portföyüm", "nav_warehouse": "Depo",
    "nav_lender": "Finansman", "nav_livestock": "Canlı Hayvan",
    "nav_ranches": "Çiftlikler", "nav_cheese": "Peynir (IT)",
    "nav_global": "Global Piyasa", "nav_tax": "Vergi", "nav_profile": "Profilim",

    "capacity": "Kapasite", "free_capacity": "Boş", "used_capacity": "Dolu",
    "free_pct": "Boş %", "after_decision": "Bu karardan sonra",
    "storage_days": "Depolama gün", "expected_exit": "Tahmini çıkış",
    "days_remaining": "Kalan gün",
    "warehouse_type": "Depo tipi",

    "product_focus": "Ürün odağı", "product_type": "Ürün",
    "p_wheat": "Buğday", "p_cattle": "Sığır", "p_sheep": "Koyun",
    "p_cheese": "Peynir", "p_mixed": "Karma",

    "balance": "Bakiye", "try_balance": "TL Bakiye",
    "usd_balance": "USD Bakiye",
    "available_balance": "Kullanılabilir", "mortgaged_balance": "Vergi ipoteğinde",
    "fx_usd_try": "USD/TL", "fx_eur_try": "EUR/TL",

    "kyc": "KYC", "kyc_status": "KYC Durumu",
    "kyc_none": "Başlanmadı", "kyc_pending": "İncelemede",
    "kyc_verified": "Doğrulandı",
    "kyc_id_no": "T.C. Kimlik No.",
    "kyc_face_check": "Yüz tanıma kontrolü",
    "kyc_face_simulated": "Simülasyon — webcam önizleme yer tutucu",
    "kyc_upload_id": "Kimlik belgesi yükle",
    "kyc_capture_face": "Yüz fotoğrafı çek",

    "tax": "Vergi", "tax_owed": "Vergi borcu", "tax_paid": "Vergisi ödenmiş",
    "tax_unpaid": "Vergisi ödenmemiş",
    "tax_dekont": "Dekont", "dekont_no": "Dekont No",
    "tax_receipts": "Vergi Dekontları",
    "tax_warning_mortgage": "Ödenmemiş vergi, TL bakiyenizde ipotek olarak tutulur.",

    "livestock": "Canlı Hayvan Piyasası",
    "species": "Tür", "breed": "Cins",
    "age_months": "Yaş (ay)", "weight_kg": "Ağırlık (kg)",
    "cow": "Sığır", "sheep": "Koyun",
    "price_usd": "Fiyat (USD)",

    "ranches": "Çiftlikler",
    "hectares": "Hektar", "head_capacity": "Hayvan kapasitesi",
    "for_sale": "Satılık", "ranch_name": "Çiftlik",

    "cheese": "İtalyan Peynir Piyasası",
    "cheese_dop": "DOP sertifikalı",
    "aged_months": "Olgunlaşma (ay)", "wheel_kg": "Tekerlek (kg)",
    "price_eur_kg": "Fiyat (EUR/kg)",
    "stock_wheels": "Stok (adet)",
    "region": "Bölge",

    "global_market": "Global Emtia Piyasası",
    "global_wheat": "Buğday — CBOT (USD/ton)",
    "global_cattle": "Canlı Sığır (USD/baş)",
    "global_cheese": "Parmigiano (EUR/kg)",
    "trade_in_usd": "Tüm takas USD üzerinden",

    "summary": "Özet", "details": "Detaylar",
    "actions": "İşlemler", "history": "Geçmiş",
    "total": "Toplam", "subtotal": "Ara toplam",
    "vat_18": "KDV %18",
    "ltv_50_warning": "Krediler canlı piyasa değerinin en fazla %50'si kadar verilir.",
    "stored_for": "Depolama süresi", "stored_by": "Yatıran",
    "remaining_after": "Bundan sonra kalan",
    "tons_short": "t",
    "occupants": "Yatıranlar",
    "who_stores_what": "Kim ne tutuyor",

    # Wallet
    "wallet": "Cüzdan", "nav_wallet": "Cüzdan",
    "deposit": "Para Yatır", "withdraw": "Para Çek", "convert": "Çevir",
    "deposit_money": "Para yatır",
    "withdraw_money": "Para çek",
    "convert_currency": "Döviz çevir",
    "bank": "Banka", "iban": "IBAN",
    "reference_no": "Referans No",
    "transactions": "İşlemler",
    "no_short_livestock": "Canlı hayvanda açığa satış yasak — satmak için sahip olmalısın.",
    "fx_spread_note": "Orta piyasa kuru ± %0.5 spread uygulanır.",
    "tagline_simple": "TL veya USD ile tahıl, hayvan, peynir al-sat.",
    "tagline_one_line": "ELÜS, kredi, canlı hayvan, peynir, global buğday — tek platformda.",
}


# Build skeleton dictionaries for other languages (start as empty, fall back to EN)
def _stub(name: str, rtl: bool = False) -> dict:
    return {"rtl": rtl, "lang_name": name}


TRANSLATIONS: Dict[str, Dict[str, object]] = {
    "en": _EN,
    "tr": _TR,
    "zh": _stub("中文"),
    "ru": _stub("Русский"),
    "hi": _stub("हिन्दी"),
    "fr": _stub("Français"),
    "de": _stub("Deutsch"),
    "uk": _stub("Українська"),
    "es": _stub("Español"),
    "ar": _stub("العربية", rtl=True),
    "fa": _stub("فارسی", rtl=True),
    "ur": _stub("اردو", rtl=True),
}

# Auto-fill any missing key with the English value so templates never crash.
for _code, _d in TRANSLATIONS.items():
    if _code == "en":
        continue
    for _k, _v in _EN.items():
        _d.setdefault(_k, _v)


def get_lang(request: Request) -> str:
    lang = request.cookies.get(LANG_COOKIE, "en")
    return lang if lang in TRANSLATIONS else "en"


def get_t(request: Request) -> dict:
    return TRANSLATIONS[get_lang(request)]
