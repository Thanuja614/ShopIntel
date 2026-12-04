"""Database initialization and clearly labeled synthetic e-commerce dataset seeder."""

from datetime import datetime, timedelta, timezone
import json
import math
import random
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from backend.core.security import hash_password
from backend.db.models.auth import Business, User
from backend.db.models.catalog import (
    Category,
    Inventory,
    InventoryMovement,
    Product,
    ProductPriceHistory,
    Supplier,
)
from backend.db.models.commerce import (
    CartActivity,
    Customer,
    CustomerInteraction,
    Order,
    OrderItem,
    PaymentTransaction,
    ShoppingCart,
)
from backend.db.models.intelligence import (
    CompetitorProduct,
    DataProcessingLog,
    MarketingCampaign,
    SavedAnalyticsView,
    UploadedDataset,
)
from backend.services.auth_service import ensure_default_roles

CATEGORY_CATALOG: list[tuple[str, str, list[tuple[str, str, float, float, str]]]] = [
    (
        "Electronics",
        "Consumer electronics, audio, and smart accessories",
        [
            ("ELEC-ANC-01", "AeroSound ANC Wireless Headphones", 179.99, 82.0, "AeroAudio"),
            ("ELEC-DAC-02", "AeroSound USB-C Travel Adapter", 29.99, 9.5, "AeroAudio"),
            ("ELEC-HUB-03", "ProDock 8-in-1 USB-C Hub", 64.99, 24.0, "VoltTech"),
            ("ELEC-KBD-04", "KeyCraft Low-Profile Mechanical Keyboard", 129.0, 52.0, "KeyCraft"),
            ("ELEC-MSE-05", "KeyCraft Ergonomic Wireless Mouse", 59.0, 21.0, "KeyCraft"),
            ("ELEC-CHG-06", "GaNFast 65W Dual Charger", 44.99, 15.0, "VoltTech"),
        ],
    ),
    (
        "Home & Living",
        "Smart home appliances, lighting, and kitchen essentials",
        [
            ("HOME-LMP-01", "Lumina Ambient Smart Desk Lamp", 74.99, 28.0, "Lumina"),
            ("HOME-BLB-02", "Lumina Wi-Fi Color LED Bulb 4-Pack", 39.99, 14.0, "Lumina"),
            ("HOME-KTL-03", "BrewMaster Precision Gooseneck Kettle", 94.0, 38.0, "BrewMaster"),
            ("HOME-GRN-04", "BrewMaster Burr Coffee Grinder", 118.0, 49.0, "BrewMaster"),
            ("HOME-AIR-05", "PureBreeze HEPA Desk Purifier", 149.0, 62.0, "PureBreeze"),
            ("HOME-FLT-06", "PureBreeze Replacement Filter 2-Pack", 34.0, 11.0, "PureBreeze"),
        ],
    ),
    (
        "Fitness & Wellness",
        "Wearables, recovery gear, and home workout equipment",
        [
            ("FIT-MAT-01", "FlexCore Pro Grip Yoga Mat", 68.0, 22.0, "FlexCore"),
            ("FIT-BLK-02", "FlexCore Cork Yoga Block Pair", 24.0, 7.5, "FlexCore"),
            ("FIT-BND-03", "PulseBand Resistance Loop Set", 32.0, 10.0, "PulseFit"),
            ("FIT-BOT-04", "HydroPeak Insulated Steel Bottle 1L", 36.0, 12.0, "HydroPeak"),
            ("FIT-MSG-05", "RecoverPro Mini Percussion Massager", 139.0, 54.0, "RecoverPro"),
            ("FIT-TRK-06", "PulseFit Smart Activity Band", 89.0, 35.0, "PulseFit"),
        ],
    ),
    (
        "Apparel & Travel",
        "Everyday carry backpacks, travel organizers, and outerwear",
        [
            ("TRV-BAG-01", "NomadPack 24L Weatherproof Backpack", 145.0, 55.0, "NomadGear"),
            ("TRV-ORG-02", "NomadPack Tech Cable Organizer", 28.0, 8.5, "NomadGear"),
            ("TRV-CUB-03", "NomadPack Compression Packing Cubes", 42.0, 13.0, "NomadGear"),
            ("TRV-JKT-04", "RidgeLine Packable Windbreaker", 98.0, 39.0, "RidgeLine"),
            ("TRV-CAP-05", "RidgeLine Breathable Trail Cap", 26.0, 8.0, "RidgeLine"),
            ("TRV-WAL-06", "SlimVault RFID Aluminum Wallet", 48.0, 14.0, "SlimVault"),
        ],
    ),
    (
        "Beauty & Personal Care",
        "Skincare tools, grooming kits, and daily wellness",
        [
            ("BTY-SRM-01", "DermaGlow Vitamin C Serum 30ml", 46.0, 12.0, "DermaGlow"),
            ("BTY-CLN-02", "DermaGlow Gentle Amino Cleanser", 28.0, 7.0, "DermaGlow"),
            ("BTY-SPF-03", "DermaGlow Daily Mineral SPF 50", 34.0, 9.0, "DermaGlow"),
            ("BTY-BRS-04", "SonicCare Facial Cleansing Brush", 79.0, 27.0, "SonicCare"),
            ("BTY-TRM-05", "PrecisionTrim Titanium Grooming Kit", 84.0, 31.0, "PrecisionTrim"),
            ("BTY-DIF-06", "CalmMist Ultrasonic Aroma Diffuser", 52.0, 18.0, "CalmMist"),
        ],
    ),
    (
        "Office & Stationery",
        "Ergonomic workspace hardware and notebooks",
        [
            ("OFF-STD-01", "ErgoLift Aluminum Laptop Stand", 54.0, 18.0, "ErgoLift"),
            ("OFF-PAD-02", "ErgoLift Wool Felt Desk Mat", 38.0, 12.0, "ErgoLift"),
            ("OFF-NTB-03", "PaperCraft Hardcover Dot Grid Notebook", 22.0, 6.0, "PaperCraft"),
            ("OFF-PEN-04", "PaperCraft Brass Rollerball Pen", 34.0, 10.0, "PaperCraft"),
            ("OFF-CAM-05", "ClearView 1080p Studio Webcam", 78.0, 29.0, "ClearView"),
            ("OFF-MIC-06", "ClearView USB Podcast Condenser Mic", 96.0, 36.0, "ClearView"),
        ],
    ),
]

# Natural co-purchase pairs for Association Rule Mining (SKU -> companion SKUs)
COPURCHASE_BUNDLES: dict[str, list[str]] = {
    "ELEC-ANC-01": ["ELEC-DAC-02", "TRV-ORG-02"],
    "ELEC-KBD-04": ["ELEC-MSE-05", "OFF-STD-01", "OFF-PAD-02"],
    "HOME-KTL-03": ["HOME-GRN-04"],
    "HOME-LMP-01": ["HOME-BLB-02"],
    "HOME-AIR-05": ["HOME-FLT-06"],
    "FIT-MAT-01": ["FIT-BLK-02", "FIT-BOT-04"],
    "TRV-BAG-01": ["TRV-ORG-02", "TRV-CUB-03"],
    "BTY-SRM-01": ["BTY-CLN-02", "BTY-SPF-03"],
    "OFF-NTB-03": ["OFF-PEN-04"],
    "OFF-CAM-05": ["OFF-MIC-06", "HOME-LMP-01"],
}


def seed_default_accounts(db: Session) -> Business:
    """Ensure default roles, demo business, and sample RBAC users exist."""
    roles = ensure_default_roles(db)

    business = db.query(Business).filter(Business.slug == "shopintel-demo-retail").first()
    if not business:
        business = Business(
            name="ShopIntel Demo Retail",
            slug="shopintel-demo-retail",
            industry="Omnichannel E-Commerce",
            currency="USD",
            timezone="UTC",
        )
        db.add(business)
        db.flush()

    demo_users = [
        ("admin@shopintel.io", "Elena Vance", "admin", "Platform Administrator", "Admin123!"),
        ("owner@shopintel.io", "Marcus Chen", "business_owner", "VP of Retail Operations", "Owner123!"),
        ("analyst@shopintel.io", "Priya Nair", "analyst", "Lead Revenue Analyst", "Analyst123!"),
        ("staff@shopintel.io", "Liam Brooks", "staff", "Inventory Coordinator", "Staff123!"),
    ]
    for email, full_name, role_name, job_title, password in demo_users:
        if not db.query(User).filter(User.email == email).first():
            db.add(
                User(
                    email=email,
                    full_name=full_name,
                    hashed_password=hash_password(password),
                    role_id=roles[role_name].id,
                    business_id=business.id,
                    job_title=job_title,
                )
            )
    db.commit()
    db.refresh(business)
    return business


def seed_synthetic_dataset(db: Session, business_id: int, force: bool = False) -> Dict[str, Any]:
    """Generate a realistic 365-day synthetic e-commerce dataset labeled is_synthetic=True."""
    existing_products = db.query(Product).filter(Product.business_id == business_id).count()
    existing_orders = db.query(Order).filter(Order.business_id == business_id).count()
    if existing_products >= 20 and existing_orders >= 100 and not force:
        seed_extended_modules(db, business_id)
        return {
            "status": "already_seeded",
            "products": existing_products,
            "orders": existing_orders,
            "is_synthetic": True,
        }

    rng = random.Random(42)
    now = datetime.now(timezone.utc)

    # 1. Suppliers
    supplier_defs = [
        ("Apex Consumer Supply", "orders@apexsupply.example", 5, 0.97),
        ("Nordic Home Goods", "supply@nordichome.example", 8, 0.94),
        ("Kinetic Wellness Co", "b2b@kineticwellness.example", 6, 0.96),
        ("Metro Apparel & Carry", "wholesale@metrocarry.example", 10, 0.91),
        ("Botanica Labs", "fulfillment@botanicalabs.example", 4, 0.98),
    ]
    suppliers: List[Supplier] = []
    for name, email, lead, rel in supplier_defs:
        sup = Supplier(
            business_id=business_id,
            name=name,
            contact_email=email,
            lead_time_days=lead,
            reliability_score=rel,
        )
        db.add(sup)
        suppliers.append(sup)
    db.flush()

    # 2. Categories, Products, Inventory
    sku_to_product: dict[str, Product] = {}
    all_products: List[Product] = []
    for idx, (cat_name, cat_desc, items) in enumerate(CATEGORY_CATALOG):
        slug = cat_name.lower().replace(" & ", "-").replace(" ", "-")
        category = (
            db.query(Category)
            .filter(Category.business_id == business_id, Category.slug == slug)
            .first()
        )
        if not category:
            category = Category(business_id=business_id, name=cat_name, slug=slug, description=cat_desc)
            db.add(category)
            db.flush()

        for item_idx, (sku, name, price, cost, brand) in enumerate(items):
            existing_prod = (
                db.query(Product)
                .filter(Product.business_id == business_id, Product.sku == sku)
                .first()
            )
            if existing_prod:
                sku_to_product[sku] = existing_prod
                all_products.append(existing_prod)
                continue

            prod = Product(
                business_id=business_id,
                category_id=category.id,
                supplier_id=suppliers[idx % len(suppliers)].id,
                sku=sku,
                name=name,
                description=f"{name} ({cat_name}) — synthetic catalog SKU for analytics validation.",
                unit_price=price,
                cost_price=cost,
                brand=brand,
                tags=f"{cat_name.lower()},{brand.lower()},synthetic",
                rating_avg=round(rng.uniform(3.9, 4.9), 2),
                view_count=rng.randint(180, 2400),
                is_synthetic=True,
            )
            db.add(prod)
            db.flush()

            # Intentionally create varied stock states (some low stock, some overstock, mostly healthy)
            if item_idx == 0 and idx in (0, 2):
                qty = rng.randint(6, 14)
                reorder_pt = 25
            elif item_idx == 5:
                qty = rng.randint(240, 340)
                reorder_pt = 20
            else:
                qty = rng.randint(35, 160)
                reorder_pt = 25

            inv = Inventory(
                business_id=business_id,
                product_id=prod.id,
                quantity_on_hand=qty,
                reorder_point=reorder_pt,
                reorder_quantity=60,
                max_stock_level=300,
                last_restocked_at=now - timedelta(days=rng.randint(3, 40)),
            )
            db.add(inv)
            db.flush()
            db.add(
                InventoryMovement(
                    inventory_id=inv.id,
                    change_qty=qty,
                    reason="synthetic_seed_opening",
                    reference_id=sku,
                )
            )
            sku_to_product[sku] = prod
            all_products.append(prod)

    # 3. Customers (140 varied RFM profiles)
    first_names = ["Alex", "Jordan", "Taylor", "Morgan", "Sam", "Casey", "Riley", "Avery", "Devon", "Quinn", "Maya", "Noah", "Lucas", "Aria", "Zoe", "Ethan"]
    last_names = ["Patel", "Kim", "Garcia", "Miller", "Davis", "Wilson", "Nguyen", "Clark", "Lewis", "Walker", "Hall", "Young", "Allen", "King"]
    cities = [("New York", "US"), ("San Francisco", "US"), ("Austin", "US"), ("Chicago", "US"), ("Toronto", "CA"), ("London", "UK"), ("Seattle", "US")]
    channels = ["organic", "paid_search", "social", "email", "referral"]

    customers: List[Customer] = []
    for i in range(1, 141):
        ext_id = f"SYN-CUST-{i:04d}"
        existing_c = (
            db.query(Customer)
            .filter(Customer.business_id == business_id, Customer.external_id == ext_id)
            .first()
        )
        if existing_c:
            customers.append(existing_c)
            continue

        fname = first_names[i % len(first_names)]
        lname = last_names[(i * 3) % len(last_names)]
        city, country = cities[i % len(cities)]
        cust = Customer(
            business_id=business_id,
            external_id=ext_id,
            full_name=f"{fname} {lname}",
            email=f"{fname.lower()}.{lname.lower()}.{i}@synthetic.example",
            city=city,
            country=country,
            acquisition_channel=channels[i % len(channels)],
            is_synthetic=True,
        )
        db.add(cust)
        customers.append(cust)
    db.flush()

    # 4. Marketing Campaigns
    campaign_specs = [
        ("Spring Refresh Promo", "email", 4500.0, 4100.0, 12.0, 95000, 7400, 290, 28400.0, 240, 210),
        ("Summer Fitness Drive", "social", 8000.0, 7650.0, 15.0, 210000, 11200, 410, 39200.0, 160, 120),
        ("Back-to-Workspace Tech", "paid_search", 11000.0, 10200.0, 10.0, 185000, 14100, 520, 58900.0, 105, 65),
        ("Autumn Loyalty VIP", "email", 3200.0, 2950.0, 18.0, 62000, 6100, 310, 34100.0, 55, 30),
        ("Holiday Peak Event", "paid_search", 15000.0, 13800.0, 20.0, 320000, 24500, 890, 104500.0, 28, 0),
        ("Referral Boost Program", "referral", 2500.0, 1950.0, 10.0, 44000, 4200, 215, 22400.0, 90, 0),
    ]
    campaigns: List[MarketingCampaign] = []
    for cname, chan, budget, spend, disc, imp, clicks, conv, rev, start_ago, end_ago in campaign_specs:
        camp = MarketingCampaign(
            business_id=business_id,
            name=cname,
            channel=chan,
            budget=budget,
            spend=spend,
            discount_percent=disc,
            impressions=imp,
            clicks=clicks,
            conversions=conv,
            attributed_revenue=rev,
            start_date=now - timedelta(days=start_ago),
            end_date=now - timedelta(days=end_ago) if end_ago > 0 else now + timedelta(days=15),
            status="completed" if end_ago > 0 else "active",
            is_synthetic=True,
        )
        db.add(camp)
        campaigns.append(camp)
    db.flush()

    # 5. Historical Orders over 365 days with seasonality, emerging trends, and co-purchase bundles
    trending_skus = {"ELEC-ANC-01", "FIT-MSG-05", "HOME-AIR-05", "OFF-CAM-05", "BTY-SRM-01", "TRV-BAG-01"}
    order_count = 0
    for days_ago in range(364, -1, -1):
        order_day = now - timedelta(days=days_ago)
        # Seasonal wave + upward growth + weekend boost + slight anomaly spikes
        seasonal = 1.0 + 0.28 * math.sin((365 - days_ago) / 365.0 * 2 * math.pi)
        growth = 0.85 + 0.45 * ((365 - days_ago) / 365.0)
        weekend = 1.2 if order_day.weekday() >= 4 else 0.95
        anomaly = 2.1 if days_ago in (42, 118) else (0.35 if days_ago == 205 else 1.0)
        daily_orders = max(1, int(round(1.3 * seasonal * growth * weekend * anomaly + rng.uniform(-0.3, 0.7))))

        for seq in range(daily_orders):
            order_count += 1
            # Bias VIP/loyal customers (first 45) to purchase more often; some customers dormant (85-140)
            if rng.random() < 0.55:
                cust = customers[rng.randint(0, 44)]
            elif days_ago > 95 and rng.random() < 0.65:
                cust = customers[rng.randint(85, 139)]
            else:
                cust = customers[rng.randint(45, 95)]

            # Emerging products sell more frequently in recent 60 days
            if days_ago < 60 and rng.random() < 0.45:
                primary = sku_to_product[rng.choice(list(trending_skus))]
            else:
                primary = rng.choice(all_products)

            selected_products = [primary]
            if primary.sku in COPURCHASE_BUNDLES and rng.random() < 0.62:
                comp_sku = rng.choice(COPURCHASE_BUNDLES[primary.sku])
                if comp_sku in sku_to_product:
                    selected_products.append(sku_to_product[comp_sku])
            elif rng.random() < 0.25:
                extra = rng.choice(all_products)
                if extra.id != primary.id:
                    selected_products.append(extra)

            subtotal = 0.0
            disc_total = 0.0
            line_items: List[OrderItem] = []
            for p in selected_products:
                qty = 1 if rng.random() < 0.78 else rng.randint(2, 3)
                gross = p.unit_price * qty
                disc = round(gross * (0.1 if rng.random() < 0.22 else 0.0), 2)
                lt = round(gross - disc, 2)
                subtotal += gross
                disc_total += disc
                is_ret = rng.random() < (0.14 if cust.id % 11 == 0 else 0.045)
                ret_reason = (
                    rng.choice(
                        [
                            "Size/Spec Mismatch",
                            "Defective / Damaged",
                            "Not As Described",
                            "Arrived Late",
                            "Changed Mind",
                        ]
                    )
                    if is_ret
                    else None
                )
                line_items.append(
                    OrderItem(
                        product_id=p.id,
                        quantity=qty,
                        unit_price=p.unit_price,
                        unit_cost=p.cost_price,
                        discount_amount=disc,
                        line_total=lt,
                        is_returned=is_ret,
                        return_reason=ret_reason,
                    )
                )

            tax = round((subtotal - disc_total) * 0.08, 2)
            shipping = 0.0 if subtotal >= 100 else 7.99
            total = round(subtotal - disc_total + tax + shipping, 2)
            ord_ts = order_day.replace(hour=rng.randint(8, 22), minute=rng.randint(0, 59))
            camp = rng.choice(campaigns) if rng.random() < 0.38 else None

            order = Order(
                business_id=business_id,
                customer_id=cust.id,
                campaign_id=camp.id if camp else None,
                order_number=f"SYN-{ord_ts.strftime('%Y%m%d')}-{order_count:05d}",
                status="completed",
                subtotal_amount=round(subtotal, 2),
                discount_amount=round(disc_total, 2),
                tax_amount=tax,
                shipping_amount=shipping,
                total_amount=total,
                channel=rng.choice(["web", "mobile_app", "web", "marketplace"]),
                ordered_at=ord_ts,
                is_synthetic=True,
                items=line_items,
            )
            db.add(order)
            db.flush()

            db.add(
                PaymentTransaction(
                    order_id=order.id,
                    payment_method=rng.choice(["credit_card", "apple_pay", "paypal", "debit_card"]),
                    status="succeeded",
                    amount=total,
                    processed_at=ord_ts,
                )
            )
            cust.total_orders += 1
            cust.lifetime_value = round(cust.lifetime_value + total, 2)
            if cust.last_order_at is None or ord_ts > cust.last_order_at:
                cust.last_order_at = ord_ts

    # 6. Shopping Carts & Funnel Activities (120 carts: converted, abandoned at cart/checkout/payment)
    for idx in range(120):
        cust = rng.choice(customers)
        prod = rng.choice(all_products)
        outcome = rng.choices(
            ["converted", "abandoned_cart", "abandoned_checkout", "payment_failed"],
            weights=[0.42, 0.28, 0.20, 0.10],
        )[0]
        ts = now - timedelta(days=rng.randint(0, 45), hours=rng.randint(0, 23))
        cart_status = "converted" if outcome == "converted" else "abandoned"
        stage = None if outcome == "converted" else outcome.replace("abandoned_", "")

        cart = ShoppingCart(
            business_id=business_id,
            customer_id=cust.id,
            session_token=f"syn-sess-{idx:04d}",
            status=cart_status,
            estimated_value=round(prod.unit_price * rng.randint(1, 2), 2),
            item_count=rng.randint(1, 3),
            abandoned_stage=stage,
            is_synthetic=True,
        )
        db.add(cart)
        db.flush()

        events = ["view", "add_to_cart"]
        if outcome in ("converted", "abandoned_checkout", "payment_failed"):
            events.append("checkout_start")
        if outcome == "payment_failed":
            events.append("payment_fail")
        if outcome == "converted":
            events.append("purchase")

        for step_idx, ev in enumerate(events):
            db.add(
                CartActivity(
                    cart_id=cart.id,
                    product_id=prod.id,
                    event_type=ev,
                    quantity=1,
                    unit_price=prod.unit_price,
                    occurred_at=ts + timedelta(minutes=step_idx * 4),
                )
            )

    # 7. Customer Interactions
    for _ in range(180):
        cust = rng.choice(customers)
        prod = rng.choice(all_products)
        db.add(
            CustomerInteraction(
                business_id=business_id,
                customer_id=cust.id,
                product_id=prod.id,
                interaction_type=rng.choice(["page_view", "search", "wishlist", "email_open", "campaign_click"]),
                occurred_at=now - timedelta(days=rng.randint(0, 60)),
            )
        )

    # 8. Record dataset entry
    db.add(
        UploadedDataset(
            business_id=business_id,
            name="Synthetic E-Commerce Benchmark Dataset (Demo Only)",
            source_type="synthetic",
            target_entity="orders_catalog_customers",
            version=1,
            row_count=order_count,
            valid_row_count=order_count,
            duplicate_count=0,
            missing_cell_count=0,
            quality_score=100.0,
            status="processed",
            is_synthetic=True,
            quality_report_json=json.dumps(
                {
                    "note": "Clearly labeled synthetic benchmark dataset generated for analytics and ML training.",
                    "products": len(all_products),
                    "customers": len(customers),
                    "orders": order_count,
                }
            ),
        )
    )
    db.commit()
    seed_extended_modules(db, business_id)

    return {
        "status": "seeded",
        "products": len(all_products),
        "customers": len(customers),
        "orders": order_count,
        "campaigns": len(campaigns),
        "is_synthetic": True,
    }


def seed_extended_modules(db: Session, business_id: int) -> None:
    """Idempotently populate competitor intelligence, price history, BI views, and processing logs."""
    rng = random.Random(108)
    now = datetime.now(timezone.utc)
    products = db.query(Product).filter(Product.business_id == business_id).all()
    if not products:
        return

    if db.query(CompetitorProduct).filter(CompetitorProduct.business_id == business_id).count() == 0:
        competitors = [
            ("NovaMart", -0.05, "value"),
            ("UrbanGoods", 0.04, "mid_market"),
            ("PeakDirect", 0.11, "premium"),
        ]
        cat_lookup = {c.id: c.name for c in db.query(Category).filter(Category.business_id == business_id).all()}
        for idx, prod in enumerate(products):
            cat_name = cat_lookup.get(prod.category_id, "General")
            for comp_name, bias, tier in competitors:
                delta = bias + rng.uniform(-0.07, 0.08)
                comp_price = round(max(9.99, prod.unit_price * (1.0 + delta)), 2)
                has_promo = (idx + len(comp_name)) % 3 == 0
                promo_price = round(comp_price * rng.uniform(0.84, 0.93), 2) if has_promo else None
                db.add(
                    CompetitorProduct(
                        business_id=business_id,
                        product_id=prod.id,
                        competitor_name=comp_name,
                        competitor_sku=f"{comp_name[:3].upper()}-{prod.sku}",
                        product_name=f"{prod.name} ({comp_name} Eq.)",
                        category_name=cat_name,
                        competitor_price=comp_price,
                        promo_price=promo_price,
                        rating_avg=round(min(4.95, max(3.4, prod.rating_avg + rng.uniform(-0.45, 0.3))), 2),
                        review_count=rng.randint(45, 920),
                        market_tier=tier,
                        availability_status="out_of_stock" if rng.random() < 0.08 else "in_stock",
                        source_name="synthetic_competitor_feed",
                        tracked_at=now - timedelta(hours=rng.randint(1, 48)),
                        is_synthetic=True,
                    )
                )

    if db.query(ProductPriceHistory).filter(ProductPriceHistory.business_id == business_id).count() == 0:
        reasons = ["seasonal_adjustment", "margin_optimization", "promotional_reset"]
        for prod in products:
            p0 = round(prod.unit_price * rng.uniform(0.92, 1.08), 2)
            p1 = round(prod.unit_price * rng.uniform(0.95, 1.05), 2)
            db.add(
                ProductPriceHistory(
                    business_id=business_id,
                    product_id=prod.id,
                    old_price=p0,
                    new_price=p1,
                    change_reason=rng.choice(reasons),
                    recorded_at=now - timedelta(days=150),
                    is_synthetic=True,
                )
            )
            db.add(
                ProductPriceHistory(
                    business_id=business_id,
                    product_id=prod.id,
                    old_price=p1,
                    new_price=prod.unit_price,
                    change_reason=rng.choice(reasons),
                    recorded_at=now - timedelta(days=45),
                    is_synthetic=True,
                )
            )

    if db.query(SavedAnalyticsView).filter(SavedAnalyticsView.business_id == business_id).count() == 0:
        views = [
            (
                "Executive Revenue & Margin Pulse",
                "bi_workspace",
                "Tracks top-line revenue, gross margin, AOV, and 30-day growth delta.",
                {"days": 90, "category": "ALL"},
                ["total_revenue", "gross_margin_pct", "average_order_value", "revenue_growth_pct"],
            ),
            (
                "Retention & Repeat Buyer Watch",
                "customer_intelligence",
                "Monitors repeat buyer ratio, high-churn cohort, and loyalty score distribution.",
                {"days": 60, "segment": "At Risk"},
                ["repeat_purchase_rate_pct", "avg_clv", "high_risk_churn_count"],
            ),
            (
                "Pricing & Returns Health Check",
                "pricing_returns",
                "Correlates promotional discount depth against return rate and net margin.",
                {"days": 120, "category": "Electronics"},
                ["return_rate_pct", "discounted_aov", "competitor_price_index"],
            ),
        ]
        for vname, mkey, vdesc, vfilters, vkpis in views:
            db.add(
                SavedAnalyticsView(
                    business_id=business_id,
                    name=vname,
                    module_key=mkey,
                    description=vdesc,
                    filters_json=json.dumps(vfilters),
                    kpis_json=json.dumps(vkpis),
                    is_shared=True,
                )
            )

    if db.query(DataProcessingLog).filter(DataProcessingLog.business_id == business_id).count() == 0:
        ds = db.query(UploadedDataset).filter(UploadedDataset.business_id == business_id).first()
        db.add(
            DataProcessingLog(
                business_id=business_id,
                dataset_id=ds.id if ds else None,
                action="synthetic_benchmark_seeded",
                status="completed",
                records_processed=len(products),
                details_json=json.dumps({"note": "Initial synthetic benchmark validation passed", "quality_score": 100.0}),
            )
        )
    db.commit()
