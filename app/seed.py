"""Comprehensive seed: farmers (wheat, cattle, sheep), warehouses by product,
lenders, traders, ranchers, Italian cheesemakers — with balances, KYC,
lots, loans, livestock, ranches, cheese stock, global trades, tax receipts."""
from __future__ import annotations
from datetime import datetime, timedelta
from app.db import SessionLocal
from app.auth import hash_password
from app.models import (
    User, Warehouse, WheatLot, WarehouseReceipt, LoanRequest, Loan,
    Livestock, Ranch, CheeseProduct, GlobalTrade, TaxReceipt, Order,
)


def seed_db() -> None:
    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            return

        pw = hash_password("demo")

        # ── Users ─────────────────────────────────────────────────────────────
        # Farmers (specialized by product)
        ahmet  = User(email="ahmet@yaman.tr",  hashed_password=pw, role="farmer",
                      name="Ahmet Yılmaz", product_focus="wheat", country="TR",
                      try_balance=485_000.0,  usd_balance=2_400.0,
                      kyc_status="verified", kyc_id_no="12345678901",
                      kyc_face_ok=True, kyc_verified_at=datetime(2024, 8, 1),
                      tax_owed_try=12_500.0)
        fatma  = User(email="fatma@yaman.tr",  hashed_password=pw, role="farmer",
                      name="Fatma Demir",   product_focus="wheat", country="TR",
                      try_balance=128_000.0,  usd_balance=600.0,
                      kyc_status="verified", kyc_id_no="22334455667",
                      kyc_face_ok=True, kyc_verified_at=datetime(2024, 9, 12),
                      tax_owed_try=0.0)
        mehmet = User(email="mehmet@yaman.tr", hashed_password=pw, role="farmer",
                      name="Mehmet Kaya",   product_focus="wheat", country="TR",
                      try_balance=312_500.0,  usd_balance=1_100.0,
                      kyc_status="verified", kyc_id_no="33445566778",
                      kyc_face_ok=True, kyc_verified_at=datetime(2024, 7, 5),
                      tax_owed_try=4_800.0)
        emine  = User(email="emine@yaman.tr",  hashed_password=pw, role="farmer",
                      name="Emine Şahin",   product_focus="cattle", country="TR",
                      try_balance=920_000.0,  usd_balance=8_400.0,
                      kyc_status="verified", kyc_id_no="44556677889",
                      kyc_face_ok=True, kyc_verified_at=datetime(2025, 1, 18),
                      tax_owed_try=22_000.0)
        hasan  = User(email="hasan@yaman.tr",  hashed_password=pw, role="farmer",
                      name="Hasan Çelik",   product_focus="sheep", country="TR",
                      try_balance=210_000.0,  usd_balance=950.0,
                      kyc_status="verified", kyc_id_no="55667788990",
                      kyc_face_ok=True, kyc_verified_at=datetime(2024, 12, 3),
                      tax_owed_try=0.0)

        # Warehouse operators (specialized)
        konya_op   = User(email="konya.silos@yaman.tr",   hashed_password=pw, role="warehouse",
                          name="Konya Silo İşletmesi", product_focus="wheat",
                          try_balance=180_000.0, usd_balance=1_200.0,
                          kyc_status="verified", kyc_face_ok=True)
        edirne_op  = User(email="edirne.silos@yaman.tr",  hashed_password=pw, role="warehouse",
                          name="Edirne Silo İşletmesi", product_focus="wheat",
                          try_balance=140_000.0, usd_balance=900.0,
                          kyc_status="verified", kyc_face_ok=True)
        kayseri_op = User(email="kayseri.barn@yaman.tr",  hashed_password=pw, role="warehouse",
                          name="Kayseri Ahır A.Ş.",     product_focus="cattle",
                          try_balance=220_000.0, usd_balance=2_100.0,
                          kyc_status="verified", kyc_face_ok=True)
        parma_op   = User(email="parma.caseificio@yaman.it", hashed_password=pw, role="warehouse",
                          name="Caseificio di Parma",     product_focus="cheese", country="IT",
                          try_balance=0.0, usd_balance=18_000.0,
                          kyc_status="verified", kyc_face_ok=True)

        # Lenders
        bank_zir = User(email="bank.zir@yaman.tr",      hashed_password=pw, role="lender",
                        name="Zir Tarım Kredi",
                        try_balance=8_500_000.0, usd_balance=120_000.0,
                        kyc_status="verified", kyc_face_ok=True)
        coop_ana = User(email="coop.anatolia@yaman.tr", hashed_password=pw, role="lender",
                        name="Anadolu Kooperatif",
                        try_balance=4_200_000.0, usd_balance=58_000.0,
                        kyc_status="verified", kyc_face_ok=True)

        # Traders (global market participants)
        trader_global = User(email="trader@yaman.tr",     hashed_password=pw, role="trader",
                             name="Global Tahıl Trader", product_focus="mixed",
                             try_balance=350_000.0, usd_balance=42_000.0,
                             kyc_status="verified", kyc_face_ok=True,
                             tax_owed_try=8_200.0)

        for u in [ahmet, fatma, mehmet, emine, hasan, konya_op, edirne_op,
                  kayseri_op, parma_op, bank_zir, coop_ana, trader_global]:
            db.add(u)
        db.flush()

        # ── Warehouses ────────────────────────────────────────────────────────
        konya_wh   = Warehouse(name="Konya Merkez Silo", operator_id=konya_op.id,
                               location="Konya Merkez", code="KY",
                               capacity_tons=5_000.0, product_type="wheat")
        edirne_wh  = Warehouse(name="Edirne Sınır Silo", operator_id=edirne_op.id,
                               location="Edirne", code="ES",
                               capacity_tons=3_500.0, product_type="wheat")
        kayseri_wh = Warehouse(name="Kayseri Süt & Et Ahırı", operator_id=kayseri_op.id,
                               location="Kayseri", code="KS",
                               capacity_tons=800.0, product_type="cattle")
        parma_wh   = Warehouse(name="Parma DOP Stagionatura", operator_id=parma_op.id,
                               location="Parma, Emilia-Romagna", code="PR",
                               capacity_tons=1_200.0, product_type="cheese")
        for w in [konya_wh, edirne_wh, kayseri_wh, parma_wh]:
            db.add(w)
        db.flush()

        # ── Wheat / commodity lots ────────────────────────────────────────────
        # Ahmet → Konya: 120 t approved (pledged, funded loan)
        ahmet_lot = WheatLot(farmer_id=ahmet.id, warehouse_id=konya_wh.id,
                             quantity_tons=120.0, grade="1. Sınıf Ekmeklik",
                             status="approved", product_type="wheat",
                             storage_days=120,
                             expected_exit_at=datetime(2025, 2, 15),
                             created_at=datetime(2024, 10, 15))
        db.add(ahmet_lot); db.flush()
        ahmet_receipt = WarehouseReceipt(receipt_no="ELÜS-2024-KY-0041",
                                         lot_id=ahmet_lot.id, farmer_id=ahmet.id,
                                         warehouse_id=konya_wh.id,
                                         quantity_tons=120.0, status="pledged",
                                         issued_at=datetime(2024, 10, 16))
        db.add(ahmet_receipt); db.flush()
        ahmet_req = LoanRequest(farmer_id=ahmet.id, receipt_id=ahmet_receipt.id,
                                amount_try=1_000_000.0, status="funded",
                                created_at=datetime(2024, 10, 17))
        db.add(ahmet_req); db.flush()
        db.add(Loan(request_id=ahmet_req.id, lender_id=bank_zir.id,
                    principal=1_000_000.0, total_repayment=1_050_000.0,
                    status="open", funded_at=datetime(2024, 10, 17)))

        # Mehmet → Konya: 95 t active (no loan yet)
        mehmet_lot = WheatLot(farmer_id=mehmet.id, warehouse_id=konya_wh.id,
                              quantity_tons=95.0, grade="1. Sınıf Ekmeklik",
                              status="approved", product_type="wheat",
                              storage_days=90,
                              expected_exit_at=datetime(2025, 2, 1),
                              created_at=datetime(2024, 11, 1))
        db.add(mehmet_lot); db.flush()
        db.add(WarehouseReceipt(receipt_no="ELÜS-2024-KY-0042",
                                lot_id=mehmet_lot.id, farmer_id=mehmet.id,
                                warehouse_id=konya_wh.id, quantity_tons=95.0,
                                status="active",
                                issued_at=datetime(2024, 11, 2)))

        # Fatma → Edirne: 80 t pending
        db.add(WheatLot(farmer_id=fatma.id, warehouse_id=edirne_wh.id,
                        quantity_tons=80.0, grade="2. Sınıf Ekmeklik",
                        status="pending", product_type="wheat",
                        storage_days=60,
                        expected_exit_at=datetime.utcnow() + timedelta(days=60),
                        created_at=datetime.utcnow() - timedelta(days=2)))

        # Mehmet → Edirne: 60 t pending (another waiting decision)
        db.add(WheatLot(farmer_id=mehmet.id, warehouse_id=edirne_wh.id,
                        quantity_tons=60.0, grade="1. Sınıf Ekmeklik",
                        status="pending", product_type="wheat",
                        storage_days=75,
                        expected_exit_at=datetime.utcnow() + timedelta(days=75),
                        created_at=datetime.utcnow() - timedelta(hours=18)))

        # Ahmet → Edirne: 45 t approved, active receipt
        ahmet_lot2 = WheatLot(farmer_id=ahmet.id, warehouse_id=edirne_wh.id,
                              quantity_tons=45.0, grade="1. Sınıf Ekmeklik",
                              status="approved", product_type="wheat",
                              storage_days=100,
                              expected_exit_at=datetime(2025, 3, 10),
                              created_at=datetime(2024, 11, 25))
        db.add(ahmet_lot2); db.flush()
        db.add(WarehouseReceipt(receipt_no="ELÜS-2024-ES-0007",
                                lot_id=ahmet_lot2.id, farmer_id=ahmet.id,
                                warehouse_id=edirne_wh.id, quantity_tons=45.0,
                                status="active",
                                issued_at=datetime(2024, 11, 26)))

        # Emine → Kayseri (cattle): 25 t equivalent (animal weight) pending
        db.add(WheatLot(farmer_id=emine.id, warehouse_id=kayseri_wh.id,
                        quantity_tons=25.0, grade="Holstein, A sınıfı",
                        status="pending", product_type="cattle",
                        storage_days=30,
                        expected_exit_at=datetime.utcnow() + timedelta(days=30),
                        created_at=datetime.utcnow() - timedelta(days=1)))

        # Hasan → Kayseri (sheep): 12 t pending
        db.add(WheatLot(farmer_id=hasan.id, warehouse_id=kayseri_wh.id,
                        quantity_tons=12.0, grade="İvesi, B sınıfı",
                        status="pending", product_type="sheep",
                        storage_days=20,
                        expected_exit_at=datetime.utcnow() + timedelta(days=20),
                        created_at=datetime.utcnow() - timedelta(days=3)))

        # Emine → Kayseri (cattle): 40 t approved (active receipt) - open loan req
        emine_lot = WheatLot(farmer_id=emine.id, warehouse_id=kayseri_wh.id,
                             quantity_tons=40.0, grade="Simmental, A sınıfı",
                             status="approved", product_type="cattle",
                             storage_days=45,
                             expected_exit_at=datetime(2025, 1, 30),
                             created_at=datetime(2024, 12, 16))
        db.add(emine_lot); db.flush()
        emine_receipt = WarehouseReceipt(receipt_no="ELÜS-2024-KS-0003",
                                          lot_id=emine_lot.id, farmer_id=emine.id,
                                          warehouse_id=kayseri_wh.id,
                                          quantity_tons=40.0, status="active",
                                          issued_at=datetime(2024, 12, 17))
        db.add(emine_receipt); db.flush()
        db.add(LoanRequest(farmer_id=emine.id, receipt_id=emine_receipt.id,
                           amount_try=320_000.0, status="open",
                           created_at=datetime(2024, 12, 18)))

        # Open loan request: Mehmet wants money against his active wheat
        mehmet_receipt = db.query(WarehouseReceipt).filter_by(
            receipt_no="ELÜS-2024-KY-0042").first()
        if mehmet_receipt:
            db.add(LoanRequest(farmer_id=mehmet.id, receipt_id=mehmet_receipt.id,
                               amount_try=750_000.0, status="open",
                               created_at=datetime.utcnow() - timedelta(days=1)))

        # ── Ranches (cattle ranches for sale) ─────────────────────────────────
        db.add_all([
            Ranch(name="Konya Hayvancılık Çiftliği", owner_id=emine.id,
                  country="TR", region="Konya/Kulu", hectares=85.0,
                  head_capacity=420, price_usd=850_000.0, for_sale=True),
            Ranch(name="Sivas Mera Çiftliği", owner_id=hasan.id,
                  country="TR", region="Sivas/Kangal", hectares=140.0,
                  head_capacity=600, price_usd=1_250_000.0, for_sale=True),
            Ranch(name="Estancia La Pampa", owner_id=trader_global.id,
                  country="AR", region="Buenos Aires Province", hectares=520.0,
                  head_capacity=2_400, price_usd=3_400_000.0, for_sale=True),
            Ranch(name="Texas Ranch — Hill Country", owner_id=trader_global.id,
                  country="US", region="Texas, Hill Country", hectares=410.0,
                  head_capacity=1_800, price_usd=4_100_000.0, for_sale=True),
            Ranch(name="Kayseri Süt Çiftliği", owner_id=emine.id,
                  country="TR", region="Kayseri/Develi", hectares=42.0,
                  head_capacity=180, price_usd=420_000.0, for_sale=False),
        ])

        # ── Livestock listings ────────────────────────────────────────────────
        db.add_all([
            Livestock(species="cow", breed="Holstein", age_months=28,
                      weight_kg=620.0, owner_id=emine.id, price_usd=2_100.0,
                      listed=True, country="TR"),
            Livestock(species="cow", breed="Simmental", age_months=24,
                      weight_kg=580.0, owner_id=emine.id, price_usd=2_400.0,
                      listed=True, country="TR"),
            Livestock(species="cow", breed="Angus", age_months=20,
                      weight_kg=540.0, owner_id=trader_global.id, price_usd=2_650.0,
                      listed=True, country="AR"),
            Livestock(species="sheep", breed="İvesi", age_months=14,
                      weight_kg=68.0, owner_id=hasan.id, price_usd=240.0,
                      listed=True, country="TR"),
            Livestock(species="sheep", breed="Kıvırcık", age_months=10,
                      weight_kg=55.0, owner_id=hasan.id, price_usd=210.0,
                      listed=True, country="TR"),
            Livestock(species="sheep", breed="Merino", age_months=18,
                      weight_kg=72.0, owner_id=trader_global.id, price_usd=290.0,
                      listed=True, country="AU"),
        ])

        # ── Italian cheese market ─────────────────────────────────────────────
        db.add_all([
            CheeseProduct(name="Parmigiano Reggiano", region="Emilia-Romagna",
                          aged_months=24, wheel_kg=38.0, seller_id=parma_op.id,
                          price_eur_per_kg=28.50, stock_wheels=42, dop_certified=True),
            CheeseProduct(name="Parmigiano Reggiano Stravecchio", region="Emilia-Romagna",
                          aged_months=36, wheel_kg=38.0, seller_id=parma_op.id,
                          price_eur_per_kg=42.00, stock_wheels=18, dop_certified=True),
            CheeseProduct(name="Pecorino Romano", region="Lazio",
                          aged_months=12, wheel_kg=22.0, seller_id=parma_op.id,
                          price_eur_per_kg=19.80, stock_wheels=60, dop_certified=True),
            CheeseProduct(name="Mozzarella di Bufala Campana", region="Campania",
                          aged_months=0, wheel_kg=0.5, seller_id=parma_op.id,
                          price_eur_per_kg=22.40, stock_wheels=320, dop_certified=True),
            CheeseProduct(name="Gorgonzola DOP", region="Lombardia/Piemonte",
                          aged_months=4, wheel_kg=12.0, seller_id=parma_op.id,
                          price_eur_per_kg=17.50, stock_wheels=55, dop_certified=True),
            CheeseProduct(name="Taleggio", region="Lombardia",
                          aged_months=2, wheel_kg=2.2, seller_id=parma_op.id,
                          price_eur_per_kg=16.20, stock_wheels=80, dop_certified=True),
        ])

        # ── Global trades history (USD) ───────────────────────────────────────
        t1 = GlobalTrade(user_id=trader_global.id, side="BUY", market="WHEAT_CBOT",
                         quantity=500.0, unit="t", price_usd=275.50,
                         total_usd=137_750.0, tax_paid=True,
                         tax_amount_try=24_795.00,
                         executed_at=datetime(2025, 1, 8))
        t2 = GlobalTrade(user_id=trader_global.id, side="SELL", market="WHEAT_CBOT",
                         quantity=300.0, unit="t", price_usd=288.40,
                         total_usd=86_520.0, tax_paid=False,
                         tax_amount_try=15_573.60,
                         executed_at=datetime(2025, 2, 22))
        t3 = GlobalTrade(user_id=ahmet.id, side="SELL", market="WHEAT_CBOT",
                         quantity=80.0, unit="t", price_usd=282.10,
                         total_usd=22_568.0, tax_paid=True,
                         tax_amount_try=4_062.24,
                         executed_at=datetime(2025, 3, 14))
        t4 = GlobalTrade(user_id=emine.id, side="BUY", market="CATTLE_LIVE",
                         quantity=12.0, unit="head", price_usd=1_820.00,
                         total_usd=21_840.0, tax_paid=False,
                         tax_amount_try=3_931.20,
                         executed_at=datetime(2025, 4, 2))
        db.add_all([t1, t2, t3, t4]); db.flush()

        # ── Open limit orders so the book isn't empty ─────────────────────────
        # Wheat CBOT bids/asks (spot ≈ $273-285)
        db.add_all([
            Order(user_id=trader_global.id, market="WHEAT_CBOT", side="BUY",
                  order_type="LIMIT", quantity=200.0, unit="t",
                  limit_price_usd=265.00, visibility="PUBLIC", status="OPEN",
                  note="bulk buy"),
            Order(user_id=trader_global.id, market="WHEAT_CBOT", side="BUY",
                  order_type="LIMIT", quantity=100.0, unit="t",
                  limit_price_usd=260.50, visibility="PUBLIC", status="OPEN"),
            Order(user_id=ahmet.id, market="WHEAT_CBOT", side="SELL",
                  order_type="LIMIT", quantity=50.0, unit="t",
                  limit_price_usd=295.00, visibility="PUBLIC", status="OPEN",
                  note="harvest forward"),
            Order(user_id=fatma.id, market="WHEAT_CBOT", side="SELL",
                  order_type="LIMIT", quantity=30.0, unit="t",
                  limit_price_usd=305.00, visibility="PRIVATE", status="OPEN",
                  note="hidden ask"),
            # Cattle live (spot ≈ $1700-2000)
            Order(user_id=emine.id, market="CATTLE_LIVE", side="SELL",
                  order_type="LIMIT", quantity=10.0, unit="head",
                  limit_price_usd=1980.00, visibility="PUBLIC", status="OPEN"),
            Order(user_id=bank_zir.id, market="CATTLE_LIVE", side="BUY",
                  order_type="LIMIT", quantity=5.0, unit="head",
                  limit_price_usd=1700.00, visibility="PRIVATE", status="OPEN",
                  note="hedge position"),
            # Item-specific (bid on livestock id=1, ranch id=1, cheese id=1)
            Order(user_id=coop_ana.id, market="LIVESTOCK:1", side="BUY",
                  order_type="LIMIT", quantity=1.0, unit="head",
                  limit_price_usd=1900.00, visibility="PUBLIC", status="OPEN",
                  note="Holstein bid"),
            Order(user_id=trader_global.id, market="RANCH:1", side="BUY",
                  order_type="LIMIT", quantity=1.0, unit="ranch",
                  limit_price_usd=780000.00, visibility="PUBLIC", status="OPEN"),
            Order(user_id=bank_zir.id, market="CHEESE:1", side="BUY",
                  order_type="LIMIT", quantity=1.0, unit="wheels",
                  limit_price_usd=1000.00, visibility="PUBLIC", status="OPEN"),
        ])

        # ── Tax receipts (dekontlar) ──────────────────────────────────────────
        db.add_all([
            TaxReceipt(user_id=trader_global.id, dekont_no="DKT-2025-000142",
                       description="KDV — WHEAT_CBOT BUY 500t",
                       amount_try=24_795.00, related_trade_id=t1.id,
                       paid_at=datetime(2025, 1, 9)),
            TaxReceipt(user_id=ahmet.id, dekont_no="DKT-2025-000287",
                       description="KDV — WHEAT_CBOT SELL 80t",
                       amount_try=4_062.24, related_trade_id=t3.id,
                       paid_at=datetime(2025, 3, 15)),
            TaxReceipt(user_id=fatma.id, dekont_no="DKT-2024-009921",
                       description="KDV — Domestic wheat sale 40t",
                       amount_try=8_500.00, related_trade_id=None,
                       paid_at=datetime(2024, 12, 1)),
        ])

        db.commit()
        print("[YAMAN] Comprehensive seed inserted (password: demo).")
    except Exception as exc:
        db.rollback()
        print(f"[YAMAN] Seed error: {exc}")
        raise
    finally:
        db.close()
