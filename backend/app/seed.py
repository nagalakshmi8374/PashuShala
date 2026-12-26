"""
Repeatable, idempotent development seed script for FarmConnect.
All records created here are marked `is_demo_data=True` and MUST NOT run in production.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from app.extensions import db
from app.models import (
    Advertisement,
    AdvertisementPackage,
    Announcement,
    AuditLog,
    Category,
    CategoryField,
    CollectionDetail,
    Commission,
    Complaint,
    Conversation,
    ConversationParticipant,
    Inventory,
    InventoryTransaction,
    Listing,
    ListingMedia,
    ListingStatusHistory,
    Message,
    NegotiationOffer,
    Notification,
    NotificationPreference,
    Order,
    OrderItem,
    OrderStatusHistory,
    Payment,
    PlatformSetting,
    PurchaseRequest,
    PurchaseRequestHistory,
    Review,
    Role,
    SellerPaymentAccount,
    Settlement,
    User,
    UserProfile,
    UserRole,
    VerificationRecord,
)
from app.utils.auth import hash_password
from app.utils.money import calculate_commission_split


def _utcnow():
    return datetime.now(timezone.utc)


def _get_or_create_role(name: str, desc: str) -> Role:
    r = Role.query.filter_by(name=name).first()
    if not r:
        r = Role(name=name, description=desc)
        db.session.add(r)
        db.session.flush()
    return r


def _assign_role(user: User, role: Role):
    if not UserRole.query.filter_by(user_id=user.id, role_id=role.id).first():
        db.session.add(UserRole(user_id=user.id, role_id=role.id, is_active=True))


def _get_or_create_user(mobile, email, full_name, password, roles, state="Telangana", district="Ranga Reddy", city="Chevella", farm_name=None, verified_seller=False, bio=None):
    u = User.query.filter_by(mobile=mobile).first()
    if u:
        return u
    u = User(
        full_name=full_name,
        mobile=mobile,
        email=email,
        password_hash=hash_password(password),
        is_mobile_verified=True,
        is_email_verified=bool(email),
        status="active",
        terms_accepted=True,
        privacy_accepted=True,
        terms_accepted_at=_utcnow(),
        is_demo_data=True,
    )
    db.session.add(u)
    db.session.flush()

    db.session.add(UserProfile(
        user_id=u.id,
        bio=bio,
        state=state,
        district=district,
        city=city,
        farm_name=farm_name,
        farm_description=f"Demonstration farm profile in {city}, {district}, {state}." if farm_name else None,
        years_of_experience=8 if farm_name else None,
        business_type="dairy_farm" if farm_name else None,
        seller_verification_status="verified" if verified_seller else ("pending" if farm_name else "unverified"),
        payment_onboarding_status="verified_mock" if verified_seller else "not_started",
    ))
    db.session.add(NotificationPreference(user_id=u.id))
    for r in roles:
        _assign_role(u, r)
    return u


def seed_database():
    # 1. Roles
    r_buyer = _get_or_create_role("buyer", "Marketplace buyer / consumer")
    r_seller = _get_or_create_role("seller", "Farmer / livestock seller")
    r_admin = _get_or_create_role("admin", "Platform administrator")
    r_super = _get_or_create_role("super_admin", "Super administrator for privileged settings")

    # 2. Platform Settings
    default_settings = [
        ("platform_name", "FarmConnect", "string", "Display name of the marketplace", True),
        ("commission_rate", "0.10", "number", "Fixed marketplace commission rate (10%)", True),
        ("cancellation_fee_inr", "500.00", "number", "Configurable cancellation fee (INR)", True),
        ("listing_expiry_days", "90", "number", "Default days before listing expires", False),
        ("purchase_request_expiry_days", "7", "number", "Default days before purchase request expires", False),
        ("maintenance_mode", "false", "boolean", "Toggle maintenance banner", True),
        ("contact_email", "support@farmconnect.in", "string", "Public support email", True),
        ("contact_phone", "+91-40-2345-6789", "string", "Public support phone placeholder", True),
    ]
    for key, val, vtype, desc, is_pub in default_settings:
        if not PlatformSetting.query.filter_by(key=key).first():
            db.session.add(PlatformSetting(key=key, value=val, value_type=vtype, description=desc, is_public=is_pub))

    # 3. Categories & configurable fields
    cat_specs = [
        ("Cows", "cows", "Dairy Animals", "Indigenous and dairy cows from local farmers.", "/images/gir-cow.jpg", False, 1),
        ("Buffaloes", "buffaloes", "Dairy Animals", "High-yield Murrah and local dairy buffaloes.", "/images/murrah-buffalo.jpg", False, 2),
        ("Goats", "goats", "Livestock", "Permitted farm goats including Osmanabadi and Jamunapari.", "/images/osmanabadi-goat.svg", False, 3),
        ("Sheep", "sheep", "Livestock", "Healthy Nellore and Deccani pasture sheep.", "/images/nellore-sheep.svg", False, 4),
        ("Chickens & Poultry", "poultry", "Poultry", "Country chickens, hens, roosters and desi poultry flocks.", "/images/country-chicken.jpg", True, 5),
        ("Ducks", "ducks", "Poultry", "Healthy farm ducks raised in natural ponds.", "/images/farm-duck.jpg", True, 6),
        ("Turkeys & Quail", "turkeys-quail", "Poultry", "Permitted farm turkeys and quail batches.", "/images/country-chicken.jpg", True, 7),
        ("Domesticated Birds", "birds", "Birds", "Legally permitted domesticated farm birds.", "/images/farm-birds.jpg", True, 8),
        ("Horses & Equine", "horses", "Other Farm Animals", "Permitted farm horses and working equine.", "/images/marwari-horse.svg", False, 9),
    ]
    cats = {}
    for name, slug, group, desc, img, multi, order in cat_specs:
        c = Category.query.filter_by(slug=slug).first()
        if not c:
            c = Category(
                name=name, slug=slug, group_name=group, description=desc,
                image_url=img, allow_multi_quantity=multi, display_order=order, is_enabled=True,
            )
            db.session.add(c)
            db.session.flush()
            if group == "Dairy Animals":
                db.session.add(CategoryField(category_id=c.id, field_key="lactation_count", label="Lactation Number", field_type="number", unit="calvings", display_order=1))
                db.session.add(CategoryField(category_id=c.id, field_key="pregnancy_status", label="Pregnancy Status", field_type="select", options=["Not pregnant", "Pregnant (1-4 mo)", "Pregnant (5-9 mo)", "Unknown"], display_order=2))
                db.session.add(CategoryField(category_id=c.id, field_key="feed_type", label="Feeding Diet", field_type="text", display_order=3))
            elif group in ("Poultry", "Birds"):
                db.session.add(CategoryField(category_id=c.id, field_key="farming_type", label="Farming Type", field_type="select", options=["Free-range", "Semi-intensive", "Backyard"], display_order=1))
            else:
                db.session.add(CategoryField(category_id=c.id, field_key="grazing_habit", label="Grazing / Feed Habit", field_type="text", display_order=1))
        cats[slug] = c

    # 4. Development Demo Accounts (NEVER used in production)
    dev_pw = "FarmConnect@2026"
    admin = _get_or_create_user("9876543200", "admin@farmconnect.demo", "Ananya Reddy (Demo Admin)", dev_pw, [r_admin, r_super], "Telangana", "Hyderabad", "Gachibowli")
    buyer = _get_or_create_user("9876543210", "buyer@farmconnect.demo", "Karthik Rao", dev_pw, [r_buyer], "Telangana", "Hyderabad", "Kukatpally")
    seller = _get_or_create_user("9876543211", "seller@farmconnect.demo", "Ramesh Naidu", dev_pw, [r_seller], "Andhra Pradesh", "Guntur", "Tenali", farm_name="Sri Lakshmi Dairy Farm", verified_seller=True, bio="Family dairy farm raising healthy Gir cows and Murrah buffaloes since 2016.")
    dual = _get_or_create_user("9876543212", "dual@farmconnect.demo", "Kavitha Devi", dev_pw, [r_buyer, r_seller], "Telangana", "Nalgonda", "Bhongir", farm_name="Green Valley Livestock & Poultry", verified_seller=True, bio="Integrated farm buying dairy stock and selling free-range country chickens and goats.")
    seller2 = _get_or_create_user("9876543213", "seller2@farmconnect.demo", "Suresh Yadav", dev_pw, [r_seller], "Andhra Pradesh", "Nellore", "Kavali", farm_name="Kavali Heritage Sheep & Birds", verified_seller=False)

    # Mock Seller Payment Account & Verification Records
    if not SellerPaymentAccount.query.filter_by(seller_id=seller.id).first():
        db.session.add(SellerPaymentAccount(
            seller_id=seller.id, provider="mock", provider_account_id="MOCKVEND_DEMO01",
            account_holder_name="Ramesh Naidu", bank_name="State Demo Bank",
            account_number_masked="XXXXXX4321", ifsc_code="DEMO0001234",
            onboarding_status="verified_mock", is_mock=True,
        ))
    if not VerificationRecord.query.filter_by(user_id=seller2.id).first():
        db.session.add(VerificationRecord(
            user_id=seller2.id, verification_type="seller_identity",
            document_type="aadhaar_masked", document_number_masked="XXXX-8842",
            farm_address_summary="Kavali Rural, Nellore District, Andhra Pradesh",
            status="pending", is_demo_verification=True,
        ))

    # 5. Advertisement Packages (sample configurable pricing)
    pkg_specs = [
        ("Standard Featured (1 Day)", "standard-1d", "Promote your listing on homepage featured strip for 24 hours.", 1, Decimal("99.00"), "homepage_featured", 1),
        ("Extended Featured (7 Days)", "extended-7d", "Top visibility in homepage and category pages for 7 days.", 7, Decimal("499.00"), "homepage_featured", 2),
        ("Premium Featured (30 Days)", "premium-30d", "Highest priority spotlight across marketplace and search for 30 days.", 30, Decimal("1499.00"), "homepage_featured", 3),
    ]
    pkgs = {}
    for name, slug, desc, days, price, placement, prio in pkg_specs:
        p = AdvertisementPackage.query.filter_by(slug=slug).first()
        if not p:
            p = AdvertisementPackage(name=name, slug=slug, description=desc, duration_days=days, price=price, placement=placement, priority=prio, is_sample_pricing=True)
            db.session.add(p)
            db.session.flush()
        pkgs[slug] = p

    # 6. Listings (Demonstration Livestock Catalog)
    if Listing.query.count() == 0:
        listings_data = [
            {
                "seller": seller, "cat": "cows", "title": "Healthy Gir Dairy Cow (Demo Listing)", "breed": "Gir", "gender": "female",
                "age_months": 42, "age_label": "3.5 years", "color": "Reddish Brown", "id_num": "TAG-GIR-101",
                "desc": "Calm, well-nourished Gir dairy cow accustomed to green fodder and open grazing. Suitable for family dairy farms.",
                "health": "Active appetite, regular deworming done on farm.", "vax": "FMD & HS vaccination recorded by seller.",
                "milk": Decimal("14.50"), "weight": Decimal("410.00"), "price": Decimal("50000.00"), "qty": 1, "unit": "animal",
                "state": "Andhra Pradesh", "district": "Guntur", "city": "Tenali", "img": "/images/gir-cow.jpg",
                "status": "active", "delivery": True, "delivery_fee": Decimal("2000.00"),
            },
            {
                "seller": seller, "cat": "cows", "title": "Sahiwal Milking Cow — 2nd Lactation", "breed": "Sahiwal", "gender": "female",
                "age_months": 48, "age_label": "4 years", "color": "Warm Brown", "id_num": "TAG-SAH-204",
                "desc": "Docile Sahiwal cow with steady milk yield. Ideal for hot climate regions in Andhra Pradesh and Telangana.",
                "health": "Good body condition score, calm temperament.", "vax": "Routine farm vaccination history available on inspection.",
                "milk": Decimal("13.00"), "weight": Decimal("395.00"), "price": Decimal("60000.00"), "qty": 1, "unit": "animal",
                "state": "Andhra Pradesh", "district": "Guntur", "city": "Tenali", "img": "/images/sahiwal-cow.svg",
                "status": "active", "delivery": True, "delivery_fee": Decimal("2500.00"),
            },
            {
                "seller": seller, "cat": "buffaloes", "title": "Murrah Dairy Buffalo — High Yield", "breed": "Murrah", "gender": "female",
                "age_months": 54, "age_label": "4.5 years", "color": "Jet Black", "id_num": "TAG-MUR-308",
                "desc": "Strong glossy Murrah buffalo with characteristic tightly curled horns. Raised on clean silage and dry fodder.",
                "health": "Healthy hooves and coat; seller invites in-person farm inspection before purchase.", "vax": "FMD vaccination note provided by seller.",
                "milk": Decimal("16.00"), "weight": Decimal("540.00"), "price": Decimal("80000.00"), "qty": 1, "unit": "animal",
                "state": "Andhra Pradesh", "district": "Guntur", "city": "Mangalagiri", "img": "/images/murrah-buffalo.jpg",
                "status": "active", "delivery": True, "delivery_fee": Decimal("3000.00"),
            },
            {
                "seller": dual, "cat": "goats", "title": "Osmanabadi Breeding Goat", "breed": "Osmanabadi", "gender": "female",
                "age_months": 18, "age_label": "1.5 years", "color": "Glossy Black", "id_num": "TAG-OSM-412",
                "desc": "Hardy Osmanabadi goat well adapted to Deccan plateau climate and mixed stall-plus-pasture feeding.",
                "health": "Active and energetic; regular farm care.", "vax": "PPR vaccinated per seller log.",
                "milk": None, "weight": Decimal("34.00"), "price": Decimal("12000.00"), "qty": 1, "unit": "animal",
                "state": "Telangana", "district": "Nalgonda", "city": "Bhongir", "img": "/images/osmanabadi-goat.svg",
                "status": "active", "delivery": False, "delivery_fee": Decimal("0.00"),
            },
            {
                "seller": seller2, "cat": "sheep", "title": "Nellore Pasture Sheep (Jodipi)", "breed": "Nellore", "gender": "male",
                "age_months": 14, "age_label": "14 months", "color": "White with Black Spots", "id_num": "TAG-NEL-515",
                "desc": "Tall-framed Nellore Jodipi sheep raised on open coastal grazing lands in Nellore district.",
                "health": "Strong build, healthy grazing appetite.", "vax": "Enterotoxaemia vaccination noted by seller.",
                "milk": None, "weight": Decimal("38.00"), "price": Decimal("14500.00"), "qty": 1, "unit": "animal",
                "state": "Andhra Pradesh", "district": "Nellore", "city": "Kavali", "img": "/images/nellore-sheep.svg",
                "status": "active", "delivery": True, "delivery_fee": Decimal("800.00"),
            },
            {
                "seller": dual, "cat": "poultry", "title": "Free-Range Country Chicken (Desi Natukodi)", "breed": "Desi Country", "gender": "mixed",
                "age_months": 5, "age_label": "5 months", "color": "Mixed Brown & Gold", "id_num": None,
                "desc": "Healthy free-range natukodi country chickens fed natural grains and farm greens. Sold per bird.",
                "health": "Active flock kept in clean ventilated night coop.", "vax": "Ranikhet baseline schedule followed.",
                "milk": None, "weight": Decimal("1.80"), "price": Decimal("450.00"), "qty": 25, "unit": "bird",
                "state": "Telangana", "district": "Nalgonda", "city": "Bhongir", "img": "/images/country-chicken.jpg",
                "status": "active", "delivery": True, "delivery_fee": Decimal("300.00"),
            },
            {
                "seller": dual, "cat": "ducks", "title": "Healthy Farm Ducks (Pond Raised)", "breed": "Indian Runner", "gender": "mixed",
                "age_months": 6, "age_label": "6 months", "color": "White & Speckled", "id_num": None,
                "desc": "Farm-raised ducks foraging beside clean shallow water ponds. Ideal for egg laying or backyard ponds.",
                "health": "Clean plumage, active swimmers.", "vax": "Standard farm care log available.",
                "milk": None, "weight": Decimal("2.10"), "price": Decimal("600.00"), "qty": 15, "unit": "bird",
                "state": "Telangana", "district": "Nalgonda", "city": "Bhongir", "img": "/images/farm-duck.jpg",
                "status": "active", "delivery": False, "delivery_fee": Decimal("0.00"),
            },
            {
                "seller": seller2, "cat": "birds", "title": "Domesticated Farm Pigeons (Pair)", "breed": "Homing Farm Pigeon", "gender": "mixed",
                "age_months": 10, "age_label": "10 months", "color": "Grey & White", "id_num": None,
                "desc": "Legally permitted domesticated farm pigeons bred in clean wooden sunlit lofts. No protected species.",
                "health": "Alert and well-fed.", "vax": None,
                "milk": None, "weight": Decimal("0.50"), "price": Decimal("900.00"), "qty": 10, "unit": "pair",
                "state": "Andhra Pradesh", "district": "Nellore", "city": "Kavali", "img": "/images/farm-birds.jpg",
                "status": "active", "delivery": False, "delivery_fee": Decimal("0.00"),
            },
            {
                "seller": seller, "cat": "horses", "title": "Marwari Farm Horse (Pending Admin Review)", "breed": "Marwari", "gender": "male",
                "age_months": 48, "age_label": "4 years", "color": "Bay Brown", "id_num": "TAG-MAR-901",
                "desc": "Calm farm horse with curved inward ears, accustomed to rural trails and gentle handling.",
                "health": "Regular hoof trimming performed.", "vax": "Tetanus vaccination noted by seller.",
                "milk": None, "weight": Decimal("430.00"), "price": Decimal("125000.00"), "qty": 1, "unit": "animal",
                "state": "Andhra Pradesh", "district": "Guntur", "city": "Tenali", "img": "/images/marwari-horse.svg",
                "status": "submitted", "delivery": False, "delivery_fee": Decimal("0.00"),
            },
            {
                "seller": dual, "cat": "goats", "title": "Beetal Dairy Goat (Awaiting Approval)", "breed": "Beetal", "gender": "female",
                "age_months": 20, "age_label": "20 months", "color": "Brown with White", "id_num": "TAG-BET-902",
                "desc": "Tall dairy goat recently submitted for marketplace moderation review.",
                "health": "Healthy coat, fed green fodder.", "vax": "Routine farm care.",
                "milk": Decimal("2.20"), "weight": Decimal("42.00"), "price": Decimal("18500.00"), "qty": 1, "unit": "animal",
                "state": "Telangana", "district": "Nalgonda", "city": "Bhongir", "img": "/images/osmanabadi-goat.svg",
                "status": "submitted", "delivery": True, "delivery_fee": Decimal("600.00"),
            },
        ]

        created_listings = []
        for item in listings_data:
            lst = Listing(
                seller_id=item["seller"].id,
                category_id=cats[item["cat"]].id,
                title=item["title"],
                breed=item["breed"],
                gender=item["gender"],
                age_months=item["age_months"],
                age_label=item["age_label"],
                color=item["color"],
                identification_number=item["id_num"],
                description=item["desc"],
                health_summary=item["health"],
                vaccination_info=item["vax"],
                milk_production_lpd=item["milk"],
                weight_kg=item["weight"],
                price=item["price"],
                unit_type=item["unit"],
                currency="INR",
                negotiation_enabled=True,
                quantity=item["qty"],
                collection_available=True,
                delivery_available=item["delivery"],
                delivery_fee_estimate=item["delivery_fee"],
                state=item["state"],
                district=item["district"],
                city=item["city"],
                private_collection_address=f"Plot 12, Farm Road, {item['city']}, {item['district']}, {item['state']}",
                seller_declaration_accepted=True,
                commission_terms_accepted=True,
                status=item["status"],
                published_at=_utcnow() - timedelta(days=5) if item["status"] == "active" else None,
                approved_by_id=admin.id if item["status"] == "active" else None,
                expires_at=_utcnow() + timedelta(days=85),
                is_demo_data=True,
                views_count=42 if item["status"] == "active" else 0,
            )
            db.session.add(lst)
            db.session.flush()
            db.session.add(ListingMedia(listing_id=lst.id, url=item["img"], alt_text=item["title"], is_cover=True, display_order=0))
            inv = Inventory(
                listing_id=lst.id, seller_id=item["seller"].id,
                total_quantity=item["qty"], available_quantity=item["qty"],
                reserved_quantity=0, sold_quantity=0, status="available",
            )
            db.session.add(inv)
            db.session.flush()
            db.session.add(InventoryTransaction(
                inventory_id=inv.id, actor_id=item["seller"].id, transaction_type="initial",
                quantity_delta=item["qty"], reference_type="listing", reference_id=lst.id,
                notes="Seeded development inventory",
            ))
            db.session.add(ListingStatusHistory(
                listing_id=lst.id, from_status=None, to_status=item["status"],
                actor_id=admin.id if item["status"] == "active" else item["seller"].id,
                reason="Seeded demonstration listing",
            ))
            created_listings.append(lst)

        gir_cow, sahiwal_cow, murrah_buffalo, osmanabadi_goat, nellore_sheep, chicken_flock = created_listings[:6]

        # 7. Active Featured Advertisements
        db.session.add(Advertisement(
            seller_id=seller.id, listing_id=gir_cow.id, package_id=pkgs["premium-30d"].id,
            placement="homepage_featured", priority=3, fee_amount=pkgs["premium-30d"].price,
            payment_status="not_charged_dev", status="active",
            starts_at=_utcnow() - timedelta(days=2), ends_at=_utcnow() + timedelta(days=28),
            approved_by_id=admin.id, impressions_count=128, clicks_count=19,
        ))
        db.session.add(Advertisement(
            seller_id=seller.id, listing_id=murrah_buffalo.id, package_id=pkgs["extended-7d"].id,
            placement="homepage_featured", priority=2, fee_amount=pkgs["extended-7d"].price,
            payment_status="not_charged_dev", status="active",
            starts_at=_utcnow() - timedelta(days=1), ends_at=_utcnow() + timedelta(days=6),
            approved_by_id=admin.id, impressions_count=74, clicks_count=11,
        ))

        # 8. Demo Scenario 1: Completed ₹50,000 Gir Cow Order (₹5,000 commission, ₹45,000 seller share)
        split_50k = calculate_commission_split(Decimal("50000.00"))
        done_order = Order(
            order_number="FC-DEMO-GIR50K",
            buyer_id=buyer.id,
            seller_id=seller.id,
            currency="INR",
            eligible_amount=split_50k["eligible_amount"],
            delivery_fee=Decimal("0.00"),
            total_amount=split_50k["eligible_amount"],
            commission_rate=split_50k["commission_rate"],
            commission_amount=split_50k["commission_amount"],
            seller_allocation=split_50k["seller_allocation"],
            paid_amount=split_50k["eligible_amount"],
            status="completed",
            payment_status="successful",
            fulfillment_type="collection",
            settlement_status="settled",
            completed_at=_utcnow() - timedelta(days=1),
            is_demo_data=True,
        )
        db.session.add(done_order)
        db.session.flush()
        db.session.add(OrderItem(
            order_id=done_order.id, listing_id=gir_cow.id,
            listing_title_snapshot="Healthy Gir Dairy Cow (Demo Sale Record)",
            breed_snapshot="Gir", image_snapshot="/images/gir-cow.jpg",
            quantity=1, unit_price=Decimal("50000.00"), subtotal=Decimal("50000.00"),
        ))
        db.session.add(CollectionDetail(
            order_id=done_order.id, collection_location="Tenali, Guntur, Andhra Pradesh",
            status="collection_completed", seller_handover_at=_utcnow() - timedelta(days=1),
            buyer_confirmed_at=_utcnow() - timedelta(days=1), notes="Smooth farm inspection and collection (demo record).",
        ))
        for st, rsn in [("awaiting_payment", "Demo order created"), ("paid", "Mock payment verified"), ("fulfilled", "Handover confirmed"), ("completed", "Buyer confirmed receipt")]:
            db.session.add(OrderStatusHistory(order_id=done_order.id, to_status=st, actor_id=buyer.id, reason=rsn))

        demo_pay = Payment(
            order_id=done_order.id, buyer_id=buyer.id, seller_id=seller.id,
            payment_type="full", provider="mock", is_mock=True,
            provider_order_id="MOCKORD_DEMO50K", provider_payment_id="MOCKPAY_DEMO50K",
            payment_method="mock_upi", amount=Decimal("50000.00"),
            eligible_animal_amount=Decimal("50000.00"), status="successful",
            reconciliation_status="matched", paid_at=_utcnow() - timedelta(days=2),
            is_demo_data=True,
        )
        db.session.add(demo_pay)
        db.session.flush()
        db.session.add(Commission(
            order_id=done_order.id, payment_id=demo_pay.id, seller_id=seller.id,
            category_id=cats["cows"].id, eligible_sale_amount=Decimal("50000.00"),
            commission_rate=Decimal("0.1000"), gross_commission=Decimal("5000.00"),
            net_commission=Decimal("5000.00"), seller_allocation=Decimal("45000.00"),
            status="recognized", is_mock=True, effective_at=_utcnow() - timedelta(days=2),
        ))
        db.session.add(Settlement(
            order_id=done_order.id, payment_id=demo_pay.id, seller_id=seller.id,
            provider="mock", provider_transfer_ref="MOCKSETT_DEMO50K",
            gross_seller_share=Decimal("45000.00"), net_payable=Decimal("45000.00"),
            status="settled", notes="Demo mock settlement completed", is_mock=True,
            settled_at=_utcnow() - timedelta(days=1),
        ))

        # 9. Demo Review (Approved Testimonial — clearly flagged as demo data)
        db.session.add(Review(
            order_id=done_order.id, listing_id=gir_cow.id,
            reviewer_id=buyer.id, target_user_id=seller.id,
            direction="buyer_to_seller", rating=5, communication_rating=5, accuracy_rating=5,
            comment="Sample demo review: Clear details, transparent pricing, and calm cow during farm inspection in Tenali.",
            status="approved", is_demo_data=True,
        ))

        # 10. Demo Scenario 2: Active Negotiation on Sahiwal Cow (₹60,000 -> ₹55,000 -> ₹57,000 counter-offer)
        pr_neg = PurchaseRequest(
            listing_id=sahiwal_cow.id, buyer_id=buyer.id, seller_id=seller.id,
            quantity=1, original_listing_price=Decimal("60000.00"),
            requested_unit_price=Decimal("55000.00"), fulfillment_type="collection",
            message="Interested in inspecting this weekend. Would you consider ₹55,000?",
            status="counter_offered", last_actor_id=seller.id,
            expires_at=_utcnow() + timedelta(days=5),
        )
        db.session.add(pr_neg)
        db.session.flush()
        db.session.add(NegotiationOffer(
            purchase_request_id=pr_neg.id, offered_by_id=buyer.id, offered_by_role="buyer",
            unit_price=Decimal("55000.00"), message="Initial buyer offer", status="superseded",
        ))
        db.session.add(NegotiationOffer(
            purchase_request_id=pr_neg.id, offered_by_id=seller.id, offered_by_role="seller",
            unit_price=Decimal("57000.00"), message="Can do ₹57,000 final for weekend collection.", status="active",
        ))
        db.session.add(PurchaseRequestHistory(
            purchase_request_id=pr_neg.id, from_status=None, to_status="pending",
            actor_id=buyer.id, note="Buyer offered ₹55,000",
        ))
        db.session.add(PurchaseRequestHistory(
            purchase_request_id=pr_neg.id, from_status="pending", to_status="counter_offered",
            actor_id=seller.id, note="Seller counter-offered ₹57,000",
        ))

        # 11. Demo Conversation
        conv = Conversation(
            subject="Inquiry: Healthy Gir Dairy Cow", listing_id=gir_cow.id,
            conversation_type="marketplace", last_message_at=_utcnow(),
        )
        db.session.add(conv)
        db.session.flush()
        db.session.add(ConversationParticipant(conversation_id=conv.id, user_id=buyer.id, last_read_at=_utcnow()))
        db.session.add(ConversationParticipant(conversation_id=conv.id, user_id=seller.id))
        db.session.add(Message(conversation_id=conv.id, sender_id=buyer.id, body="Namaste Ramesh garu, is the Gir cow available for morning visit this Saturday?"))
        db.session.add(Message(conversation_id=conv.id, sender_id=seller.id, body="Namaste Karthik! Yes, you are welcome between 7 AM and 10 AM at our Tenali farm."))

        # 12. Sample Complaint & Notifications
        db.session.add(Complaint(
            ticket_number="CMP-DEMO-1001", user_id=buyer.id, listing_id=chicken_flock.id,
            category="incorrect_listing", subject="Sample Support Ticket: Delivery fee clarification",
            description="Sample demo ticket asking for clarity on local delivery estimate for country chicken orders.",
            priority="low", status="open",
        ))
        db.session.add(Notification(
            user_id=buyer.id, type="counter_offer_received", title="Counter-offer received on Sahiwal Cow",
            message="Seller countered with ₹57,000 (down from ₹60,000). Review and accept to create your order.",
            link="/buyer/purchase-requests",
        ))
        db.session.add(Notification(
            user_id=seller.id, type="settlement_updated", title="Demo settlement completed",
            message="₹45,000 settled for order FC-DEMO-GIR50K (₹5,000 platform commission recorded).",
            link="/seller/settlements",
        ))
        db.session.add(AuditLog(
            actor_id=admin.id, actor_role="admin", action="seed_initialized",
            resource_type="system", resource_id="demo_env",
            new_value={"commission_rate": "0.10", "demo_order": "FC-DEMO-GIR50K"},
            reason="Development demonstration seed initialized",
        ))

    db.session.commit()
    return True
