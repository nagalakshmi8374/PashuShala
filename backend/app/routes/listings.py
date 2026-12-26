from datetime import datetime, timedelta, timezone
from decimal import Decimal
from flask import Blueprint, g, request
from sqlalchemy import and_, or_
from app.extensions import db
from app.models import (
    Category,
    Favorite,
    FraudReport,
    Listing,
    ListingAttribute,
    ListingMedia,
    ListingReport,
    ListingStatusHistory,
    RecentlyViewed,
    Review,
    User,
)
from app.services.domain import ensure_inventory, get_active_ad_map
from app.utils.auth import auth_optional, auth_required, seller_required
from app.utils.money import calculate_commission_split, to_decimal
from app.utils.notifications import create_notification
from app.utils.pagination import paginate_query
from app.utils.responses import APIError, success_response
from app.utils.security import sanitize_text
from app.utils.state_machine import validate_transition
from app.utils.uploads import save_uploaded_image

listings_bp = Blueprint("listings", __name__, url_prefix="/api/v1")


def _utcnow():
    return datetime.now(timezone.utc)


def _apply_listing_filters(query):
    q = sanitize_text(request.args.get("q"), 120)
    category = sanitize_text(request.args.get("category"), 120)
    group = sanitize_text(request.args.get("group"), 60)
    breed = sanitize_text(request.args.get("breed"), 120)
    state = sanitize_text(request.args.get("state"), 80)
    district = sanitize_text(request.args.get("district"), 80)
    location = sanitize_text(request.args.get("location"), 120)
    gender = sanitize_text(request.args.get("gender"), 30)
    min_price = request.args.get("min_price")
    max_price = request.args.get("max_price")
    min_age = request.args.get("min_age")
    max_age = request.args.get("max_age")
    verified_only = request.args.get("verified_only") == "true"
    availability = request.args.get("availability", "active")

    if availability == "all":
        query = query.filter(Listing.status.in_(["active", "reserved", "sold"]))
    else:
        query = query.filter(Listing.status == "active")

    if q:
        pattern = f"%{q}%"
        query = query.filter(or_(
            Listing.title.ilike(pattern),
            Listing.breed.ilike(pattern),
            Listing.description.ilike(pattern),
            Listing.city.ilike(pattern),
            Listing.district.ilike(pattern),
            Listing.state.ilike(pattern),
        ))
    if category:
        cat = Category.query.filter(or_(Category.id == category, Category.slug == category)).first()
        if cat:
            child_ids = [c.id for c in Category.query.filter_by(parent_id=cat.id).all()]
            query = query.filter(Listing.category_id.in_([cat.id, *child_ids]))
        else:
            query = query.filter(Listing.category_id == "__none__")
    if group:
        group_cat_ids = [c.id for c in Category.query.filter(Category.group_name.ilike(group)).all()]
        query = query.filter(Listing.category_id.in_(group_cat_ids or ["__none__"]))
    if breed:
        query = query.filter(Listing.breed.ilike(f"%{breed}%"))
    if state:
        query = query.filter(Listing.state.ilike(f"%{state}%"))
    if district:
        query = query.filter(Listing.district.ilike(f"%{district}%"))
    if location:
        pattern = f"%{location}%"
        query = query.filter(or_(
            Listing.state.ilike(pattern),
            Listing.district.ilike(pattern),
            Listing.city.ilike(pattern),
        ))
    if gender and gender in ("female", "male", "mixed"):
        query = query.filter(Listing.gender == gender)
    if min_price:
        try:
            query = query.filter(Listing.price >= Decimal(str(min_price)))
        except Exception:
            pass
    if max_price:
        try:
            query = query.filter(Listing.price <= Decimal(str(max_price)))
        except Exception:
            pass
    if min_age:
        try:
            query = query.filter(Listing.age_months >= int(min_age))
        except Exception:
            pass
    if max_age:
        try:
            query = query.filter(Listing.age_months <= int(max_age))
        except Exception:
            pass
    if verified_only:
        from app.models.auth import UserProfile
        query = query.join(UserProfile, UserProfile.user_id == Listing.seller_id).filter(
            UserProfile.seller_verification_status == "verified"
        )

    sort = request.args.get("sort", "newest")
    if sort == "price_asc":
        query = query.order_by(Listing.price.asc())
    elif sort == "price_desc":
        query = query.order_by(Listing.price.desc())
    elif sort == "relevance":
        query = query.order_by(Listing.views_count.desc(), Listing.created_at.desc())
    else:
        query = query.order_by(Listing.published_at.desc().nullslast(), Listing.created_at.desc())
    return query


@listings_bp.get("/listings")
@listings_bp.get("/listings/search")
@auth_optional
def list_public_listings():
    query = Listing.query.filter(Listing.deleted_at.is_(None))
    query = _apply_listing_filters(query)
    items, meta = paginate_query(query)
    ad_map = get_active_ad_map()

    fav_ids = set()
    if g.current_user:
        fav_ids = {f.listing_id for f in Favorite.query.filter_by(user_id=g.current_user.id).all()}

    data = []
    for lst in items:
        ad = ad_map.get(lst.id)
        d = lst.to_dict(include_private=False, is_featured=bool(ad), active_ad_id=ad.id if ad else None)
        d["is_wishlisted"] = lst.id in fav_ids
        data.append(d)
    return success_response(data, metadata=meta)


@listings_bp.get("/listings/featured")
@auth_optional
def list_featured_listings():
    ad_map = get_active_ad_map()
    fav_ids = set()
    if g.current_user:
        fav_ids = {f.listing_id for f in Favorite.query.filter_by(user_id=g.current_user.id).all()}

    featured = []
    # 1. Active approved advertisements first (ordered by priority)
    for lid, ad in list(ad_map.items())[:8]:
        if ad.listing and ad.listing.status == "active" and not ad.listing.deleted_at:
            d = ad.listing.to_dict(include_private=False, is_featured=True, active_ad_id=ad.id)
            d["is_wishlisted"] = ad.listing.id in fav_ids
            featured.append(d)

    # 2. Fill remaining showcase slots with newest active listings (not labeled as paid ad)
    if len(featured) < 6:
        existing_ids = {x["id"] for x in featured}
        extras = (
            Listing.query.filter(
                Listing.status == "active",
                Listing.deleted_at.is_(None),
                ~Listing.id.in_(existing_ids or {"__none__"}),
            )
            .order_by(Listing.created_at.desc())
            .limit(6 - len(featured))
            .all()
        )
        for lst in extras:
            d = lst.to_dict(include_private=False, is_featured=False)
            d["is_wishlisted"] = lst.id in fav_ids
            featured.append(d)

    return success_response(featured)


@listings_bp.get("/listings/<listing_id>")
@auth_optional
def get_listing_detail(listing_id: str):
    lst = Listing.query.filter_by(id=listing_id).filter(Listing.deleted_at.is_(None)).first()
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")

    user = g.current_user
    is_owner = user and user.id == lst.seller_id
    is_admin = user and (user.has_role("admin") or user.has_role("super_admin"))

    if lst.status not in ("active", "reserved", "sold") and not (is_owner or is_admin):
        raise APIError("This listing is not currently publicly available.", 404, "LISTING_NOT_PUBLIC")

    # Increment view counter for non-owner visits
    if not is_owner:
        lst.views_count = (lst.views_count or 0) + 1
        if user:
            rv = RecentlyViewed.query.filter_by(user_id=user.id, listing_id=lst.id).first()
            if rv:
                rv.viewed_at = _utcnow()
            else:
                db.session.add(RecentlyViewed(user_id=user.id, listing_id=lst.id, viewed_at=_utcnow()))
        db.session.commit()

    ad_map = get_active_ad_map()
    ad = ad_map.get(lst.id)
    data = lst.to_dict(
        include_private=bool(is_owner or is_admin),
        include_seller=True,
        is_featured=bool(ad),
        active_ad_id=ad.id if ad else None,
    )
    data["is_wishlisted"] = bool(user and Favorite.query.filter_by(user_id=user.id, listing_id=lst.id).first())
    reviews = (
        Review.query.filter_by(target_user_id=lst.seller_id, status="approved", direction="buyer_to_seller")
        .order_by(Review.created_at.desc())
        .limit(10)
        .all()
    )
    data["seller_reviews"] = [r.to_dict() for r in reviews]
    if reviews:
        data["seller_avg_rating"] = round(sum(r.rating for r in reviews) / len(reviews), 1)
        data["seller_review_count"] = len(reviews)
    else:
        data["seller_avg_rating"] = None
        data["seller_review_count"] = 0

    return success_response(data)


@listings_bp.post("/listings/<listing_id>/report")
@auth_optional
def report_listing(listing_id: str):
    lst = Listing.query.filter_by(id=listing_id).first()
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    reason_category = sanitize_text(data.get("reason_category", "fraud"), 60)
    description = sanitize_text(data.get("description"), 2000)
    if len(description) < 10:
        raise APIError("Please provide at least 10 characters describing the concern.", 400, "VALIDATION_ERROR")

    reporter_id = g.current_user.id if g.current_user else None
    rep = ListingReport(
        listing_id=lst.id,
        reporter_id=reporter_id,
        reason_category=reason_category,
        description=description,
        status="open",
    )
    db.session.add(rep)
    db.session.add(FraudReport(
        reporter_id=reporter_id,
        target_type="listing",
        target_id=lst.id,
        category=reason_category,
        description=description,
        status="open",
    ))
    db.session.commit()
    return success_response(rep.to_dict(), message="Report submitted. Our moderation team will review it promptly.", status_code=201)


# ------------------------------------------------------------------
# Seller Listing Endpoints
# ------------------------------------------------------------------

@listings_bp.get("/seller/listings")
@seller_required
def seller_list_listings():
    status = request.args.get("status")
    q = sanitize_text(request.args.get("q"), 120)
    query = Listing.query.filter_by(seller_id=g.current_user.id).filter(Listing.deleted_at.is_(None))
    if status and status != "all":
        query = query.filter(Listing.status == status)
    if q:
        query = query.filter(or_(Listing.title.ilike(f"%{q}%"), Listing.breed.ilike(f"%{q}%")))
    query = query.order_by(Listing.updated_at.desc())
    items, meta = paginate_query(query, default_per_page=20)
    return success_response([l.to_dict(include_private=True) for l in items], metadata=meta)


@listings_bp.get("/seller/listings/<listing_id>")
@seller_required
def seller_get_listing(listing_id: str):
    lst = Listing.query.filter_by(id=listing_id).filter(Listing.deleted_at.is_(None)).first()
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    if lst.seller_id != g.current_user.id and not (g.current_user.has_role("admin") or g.current_user.has_role("super_admin")):
        raise APIError("Forbidden.", 403, "FORBIDDEN")
    return success_response(lst.to_dict(include_private=True))


@listings_bp.post("/seller/listings")
@seller_required
def seller_create_listing():
    data = request.get_json(silent=True) or {}
    category_id = data.get("category_id")
    cat = Category.query.filter(or_(Category.id == category_id, Category.slug == category_id)).first()
    if not cat or not cat.is_enabled or cat.is_restricted or cat.is_archived:
        raise APIError("Selected category is unavailable or restricted.", 400, "INVALID_CATEGORY")

    title = sanitize_text(data.get("title"), 180)
    breed = sanitize_text(data.get("breed"), 120)
    description = sanitize_text(data.get("description"), 4000)
    state = sanitize_text(data.get("state"), 80)
    district = sanitize_text(data.get("district"), 80)
    city = sanitize_text(data.get("city"), 100)

    try:
        price = to_decimal(data.get("price"))
        quantity = max(1, int(data.get("quantity", 1)))
    except Exception:
        raise APIError("Enter a valid numeric price and quantity.", 400, "VALIDATION_ERROR")

    if not cat.allow_multi_quantity:
        quantity = 1

    submit_now = bool(data.get("submit_now", False))
    field_errors = {}
    if len(title) < 3:
        field_errors["title"] = "Title must be at least 3 characters."
    if len(breed) < 2:
        field_errors["breed"] = "Breed is required."
    if len(description) < 10:
        field_errors["description"] = "Description must be at least 10 characters."
    if price <= Decimal("0.00"):
        field_errors["price"] = "Asking price must be greater than ₹0."
    if not state or not district or not city:
        field_errors["location"] = "State, district, and city/village are required."
    if submit_now and (not data.get("seller_declaration_accepted") or not data.get("commission_terms_accepted")):
        field_errors["declaration"] = "Please accept the seller welfare declaration and 10% commission terms."
    if field_errors:
        raise APIError("Please fix the highlighted fields.", 400, "VALIDATION_ERROR", field_errors)

    initial_status = "submitted" if submit_now else "draft"
    lst = Listing(
        seller_id=g.current_user.id,
        category_id=cat.id,
        title=title,
        breed=breed,
        gender=sanitize_text(data.get("gender"), 30) or None,
        age_months=int(data["age_months"]) if data.get("age_months") not in (None, "") else None,
        age_label=sanitize_text(data.get("age_label"), 60) or None,
        color=sanitize_text(data.get("color"), 60) or None,
        identification_number=sanitize_text(data.get("identification_number"), 80) or None,
        description=description,
        health_summary=sanitize_text(data.get("health_summary"), 2000) or None,
        vaccination_info=sanitize_text(data.get("vaccination_info"), 2000) or None,
        milk_production_lpd=to_decimal(data["milk_production_lpd"]) if data.get("milk_production_lpd") not in (None, "") else None,
        weight_kg=to_decimal(data["weight_kg"]) if data.get("weight_kg") not in (None, "") else None,
        price=price,
        unit_type=sanitize_text(data.get("unit_type", "animal"), 30),
        currency="INR",
        negotiation_enabled=bool(data.get("negotiation_enabled", True)),
        min_acceptable_price=to_decimal(data["min_acceptable_price"]) if data.get("min_acceptable_price") not in (None, "") else None,
        quantity=quantity,
        collection_available=bool(data.get("collection_available", True)),
        delivery_available=bool(data.get("delivery_available", False)),
        delivery_fee_estimate=to_decimal(data.get("delivery_fee_estimate", "0.00")),
        delivery_terms=sanitize_text(data.get("delivery_terms"), 1000) or None,
        state=state,
        district=district,
        city=city,
        postal_code=sanitize_text(data.get("postal_code"), 10) or None,
        private_collection_address=sanitize_text(data.get("private_collection_address"), 500) or None,
        seller_declaration_accepted=bool(data.get("seller_declaration_accepted", False)),
        commission_terms_accepted=bool(data.get("commission_terms_accepted", False)),
        expires_at=_utcnow() + timedelta(days=90),
        status=initial_status,
    )
    db.session.add(lst)
    db.session.flush()

    # Media URLs
    media_list = data.get("media") or []
    for idx, m in enumerate(media_list):
        url = m.get("url") if isinstance(m, dict) else str(m)
        if url:
            db.session.add(ListingMedia(
                listing_id=lst.id,
                url=url[:500],
                alt_text=sanitize_text(m.get("alt_text", title) if isinstance(m, dict) else title, 200),
                is_cover=bool(m.get("is_cover", idx == 0) if isinstance(m, dict) else idx == 0),
                display_order=idx,
            ))

    # Dynamic category-specific attributes
    attrs = data.get("attributes") or {}
    if isinstance(attrs, dict):
        for k, v in attrs.items():
            if v not in (None, ""):
                db.session.add(ListingAttribute(
                    listing_id=lst.id,
                    field_key=sanitize_text(str(k), 60),
                    field_value=sanitize_text(str(v), 1000),
                ))

    ensure_inventory(lst)
    db.session.add(ListingStatusHistory(
        listing_id=lst.id,
        from_status=None,
        to_status=initial_status,
        actor_id=g.current_user.id,
        reason="Listing submitted for admin review" if submit_now else "Draft created",
    ))

    if submit_now:
        create_notification(
            g.current_user.id,
            "listing_submitted",
            "Listing submitted for review",
            f"Your listing '{lst.title}' has been submitted and is awaiting admin approval.",
            link=f"/seller/listings/{lst.id}",
        )

    db.session.commit()
    split = calculate_commission_split(lst.price)
    resp_data = lst.to_dict(include_private=True)
    resp_data["commission_preview"] = {
        "selling_price": str(split["eligible_amount"]),
        "commission_rate": "10%",
        "commission_amount": str(split["commission_amount"]),
        "estimated_seller_share": str(split["seller_allocation"]),
    }
    return success_response(resp_data, message="Listing created successfully.", status_code=201)


@listings_bp.patch("/seller/listings/<listing_id>")
@seller_required
def seller_update_listing(listing_id: str):
    lst = Listing.query.filter_by(id=listing_id).filter(Listing.deleted_at.is_(None)).first()
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    if lst.seller_id != g.current_user.id and not (g.current_user.has_role("admin") or g.current_user.has_role("super_admin")):
        raise APIError("Forbidden.", 403, "FORBIDDEN")

    data = request.get_json(silent=True) or {}
    material_changed = False
    for field in ("title", "breed", "gender", "age_label", "color", "identification_number", "description", "health_summary", "vaccination_info", "delivery_terms", "state", "district", "city", "postal_code", "private_collection_address"):
        if field in data:
            val = sanitize_text(data[field], 4000) or None
            if field in ("title", "breed", "description") and val != getattr(lst, field):
                material_changed = True
            setattr(lst, field, val)

    if "price" in data:
        new_price = to_decimal(data["price"])
        if new_price <= Decimal("0.00"):
            raise APIError("Price must be greater than zero.", 400, "VALIDATION_ERROR")
        if new_price != lst.price:
            material_changed = True
        lst.price = new_price
    if "min_acceptable_price" in data:
        lst.min_acceptable_price = to_decimal(data["min_acceptable_price"]) if data["min_acceptable_price"] not in (None, "") else None
    if "milk_production_lpd" in data:
        lst.milk_production_lpd = to_decimal(data["milk_production_lpd"]) if data["milk_production_lpd"] not in (None, "") else None
    if "weight_kg" in data:
        lst.weight_kg = to_decimal(data["weight_kg"]) if data["weight_kg"] not in (None, "") else None
    if "age_months" in data and data["age_months"] not in (None, ""):
        lst.age_months = int(data["age_months"])
    if "negotiation_enabled" in data:
        lst.negotiation_enabled = bool(data["negotiation_enabled"])
    if "collection_available" in data:
        lst.collection_available = bool(data["collection_available"])
    if "delivery_available" in data:
        lst.delivery_available = bool(data["delivery_available"])
    if "delivery_fee_estimate" in data:
        lst.delivery_fee_estimate = to_decimal(data["delivery_fee_estimate"])
    if "seller_declaration_accepted" in data:
        lst.seller_declaration_accepted = bool(data["seller_declaration_accepted"])
    if "commission_terms_accepted" in data:
        lst.commission_terms_accepted = bool(data["commission_terms_accepted"])

    if "attributes" in data and isinstance(data["attributes"], dict):
        ListingAttribute.query.filter_by(listing_id=lst.id).delete()
        for k, v in data["attributes"].items():
            if v not in (None, ""):
                db.session.add(ListingAttribute(listing_id=lst.id, field_key=sanitize_text(str(k), 60), field_value=sanitize_text(str(v), 1000)))

    # Material edits to an active approved listing require re-review
    if material_changed and lst.status == "active" and not g.current_user.has_role("admin"):
        old_status = lst.status
        lst.status = "under_review"
        db.session.add(ListingStatusHistory(
            listing_id=lst.id,
            from_status=old_status,
            to_status="under_review",
            actor_id=g.current_user.id,
            reason="Material edits submitted; re-approval required.",
        ))

    db.session.commit()
    return success_response(lst.to_dict(include_private=True), message="Listing updated successfully.")


@listings_bp.post("/seller/listings/<listing_id>/submit")
@seller_required
def seller_submit_listing(listing_id: str):
    lst = Listing.query.filter_by(id=listing_id, seller_id=g.current_user.id).first()
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    if not lst.seller_declaration_accepted or not lst.commission_terms_accepted:
        lst.seller_declaration_accepted = True
        lst.commission_terms_accepted = True
    validate_transition("listing", lst.status, "submitted")
    old = lst.status
    lst.status = "submitted"
    db.session.add(ListingStatusHistory(
        listing_id=lst.id, from_status=old, to_status="submitted", actor_id=g.current_user.id, reason="Submitted for admin approval"
    ))
    create_notification(
        g.current_user.id, "listing_submitted", "Listing submitted",
        f"'{lst.title}' is now awaiting admin approval.", link=f"/seller/listings/{lst.id}"
    )
    db.session.commit()
    return success_response(lst.to_dict(include_private=True), message="Listing submitted for admin approval.")


@listings_bp.post("/seller/listings/<listing_id>/pause")
@seller_required
def seller_pause_listing(listing_id: str):
    lst = Listing.query.filter_by(id=listing_id, seller_id=g.current_user.id).first()
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    validate_transition("listing", lst.status, "paused")
    old = lst.status
    lst.status = "paused"
    db.session.add(ListingStatusHistory(
        listing_id=lst.id, from_status=old, to_status="paused", actor_id=g.current_user.id, reason="Paused by seller"
    ))
    db.session.commit()
    return success_response(lst.to_dict(include_private=True), message="Listing paused.")


@listings_bp.post("/seller/listings/<listing_id>/resume")
@seller_required
def seller_resume_listing(listing_id: str):
    lst = Listing.query.filter_by(id=listing_id, seller_id=g.current_user.id).first()
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    validate_transition("listing", lst.status, "active")
    old = lst.status
    lst.status = "active"
    db.session.add(ListingStatusHistory(
        listing_id=lst.id, from_status=old, to_status="active", actor_id=g.current_user.id, reason="Resumed by seller"
    ))
    db.session.commit()
    return success_response(lst.to_dict(include_private=True), message="Listing is now active.")


@listings_bp.post("/seller/listings/<listing_id>/media")
@seller_required
def seller_upload_listing_media(listing_id: str):
    lst = Listing.query.filter_by(id=listing_id, seller_id=g.current_user.id).first()
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    if "file" not in request.files:
        raise APIError("Image file is required.", 400, "INVALID_FILE")
    saved = save_uploaded_image(request.files["file"], subfolder="listings")
    has_cover = any(m.is_cover for m in lst.media)
    media = ListingMedia(
        listing_id=lst.id,
        url=saved["url"],
        alt_text=lst.title,
        is_cover=not has_cover,
        display_order=len(lst.media),
    )
    db.session.add(media)
    db.session.commit()
    return success_response(media.to_dict(), message="Image uploaded.", status_code=201)


@listings_bp.post("/seller/media/upload")
@seller_required
def seller_standalone_media_upload():
    """Upload media before saving a new draft listing."""
    if "file" not in request.files:
        raise APIError("Image file is required.", 400, "INVALID_FILE")
    saved = save_uploaded_image(request.files["file"], subfolder="listings")
    return success_response(saved, message="Image uploaded.", status_code=201)


@listings_bp.delete("/seller/listings/<listing_id>/media/<media_id>")
@seller_required
def seller_delete_listing_media(listing_id: str, media_id: str):
    lst = Listing.query.filter_by(id=listing_id, seller_id=g.current_user.id).first()
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    media = ListingMedia.query.filter_by(id=media_id, listing_id=lst.id).first()
    if not media:
        raise APIError("Media not found.", 404, "NOT_FOUND")
    db.session.delete(media)
    db.session.commit()
    return success_response(None, message="Image removed.")


@listings_bp.delete("/seller/listings/<listing_id>")
@seller_required
def seller_archive_listing(listing_id: str):
    lst = Listing.query.filter_by(id=listing_id, seller_id=g.current_user.id).first()
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    lst.status = "removed"
    lst.deleted_at = _utcnow()
    db.session.add(ListingStatusHistory(
        listing_id=lst.id, from_status="active", to_status="removed", actor_id=g.current_user.id, reason="Archived by seller"
    ))
    db.session.commit()
    return success_response(None, message="Listing archived.")
