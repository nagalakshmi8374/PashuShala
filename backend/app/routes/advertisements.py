from datetime import datetime, timedelta, timezone
from flask import Blueprint, g, request
from app.extensions import db
from app.models import Advertisement, AdvertisementEvent, AdvertisementPackage, Listing
from app.services.domain import expire_outdated_advertisements
from app.utils.auth import auth_optional, seller_required
from app.utils.responses import APIError, success_response
from app.utils.security import sanitize_text

ads_bp = Blueprint("advertisements", __name__, url_prefix="/api/v1")


def _utcnow():
    return datetime.now(timezone.utc)


@ads_bp.get("/advertisement-packages")
def list_packages():
    pkgs = AdvertisementPackage.query.filter_by(is_active=True).order_by(AdvertisementPackage.duration_days.asc()).all()
    return success_response([p.to_dict() for p in pkgs])


@ads_bp.get("/advertisements/active")
@auth_optional
def list_active_ads():
    expire_outdated_advertisements()
    placement = request.args.get("placement")
    category_id = request.args.get("category_id")
    now = _utcnow()

    query = Advertisement.query.filter(Advertisement.status == "active").order_by(
        Advertisement.priority.desc(), Advertisement.created_at.desc()
    )
    if placement:
        query = query.filter(Advertisement.placement == placement)

    results = []
    for ad in query.all():
        ends = ad.ends_at
        if ends and ends.tzinfo is None:
            ends = ends.replace(tzinfo=timezone.utc)
        starts = ad.starts_at
        if starts and starts.tzinfo is None:
            starts = starts.replace(tzinfo=timezone.utc)
        if starts and starts > now:
            continue
        if ends and ends <= now:
            continue
        if not ad.listing or ad.listing.status != "active" or ad.listing.deleted_at is not None:
            continue
        if category_id and ad.listing.category_id != category_id:
            continue
        results.append(ad.to_dict(include_listing=True))
    return success_response(results)


@ads_bp.post("/advertisements/<ad_id>/event")
@auth_optional
def track_ad_event(ad_id: str):
    ad = db.session.get(Advertisement, ad_id)
    if not ad:
        raise APIError("Advertisement not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    event_type = data.get("event_type", "impression")
    if event_type not in ("impression", "click"):
        event_type = "impression"
    if event_type == "impression":
        ad.impressions_count += 1
    else:
        ad.clicks_count += 1
    db.session.add(AdvertisementEvent(
        advertisement_id=ad.id,
        event_type=event_type,
        user_id=g.current_user.id if g.current_user else None,
    ))
    db.session.commit()
    return success_response({"impressions": ad.impressions_count, "clicks": ad.clicks_count})


@ads_bp.get("/seller/advertisements")
@seller_required
def seller_list_ads():
    expire_outdated_advertisements()
    db.session.commit()
    ads = Advertisement.query.filter_by(seller_id=g.current_user.id).order_by(Advertisement.created_at.desc()).all()
    return success_response([a.to_dict(include_listing=True) for a in ads])


@ads_bp.post("/seller/advertisements")
@seller_required
def seller_create_ad():
    data = request.get_json(silent=True) or {}
    listing_id = data.get("listing_id")
    package_id = data.get("package_id")

    lst = Listing.query.filter_by(id=listing_id, seller_id=g.current_user.id).first()
    if not lst or lst.status != "active":
        raise APIError("Only your active approved listings can be promoted.", 400, "LISTING_NOT_ELIGIBLE")
    pkg = AdvertisementPackage.query.filter_by(id=package_id, is_active=True).first()
    if not pkg:
        raise APIError("Selected advertisement package not found.", 404, "PACKAGE_NOT_FOUND")

    starts_at = _utcnow()
    if data.get("starts_at"):
        try:
            starts_at = datetime.fromisoformat(str(data["starts_at"]).replace("Z", "+00:00"))
        except Exception:
            starts_at = _utcnow()
    ends_at = starts_at + timedelta(days=pkg.duration_days)

    ad = Advertisement(
        seller_id=g.current_user.id,
        listing_id=lst.id,
        package_id=pkg.id,
        placement=pkg.placement,
        priority=pkg.priority,
        fee_amount=pkg.price,
        payment_status="not_charged_dev",
        status="pending",
        starts_at=starts_at,
        ends_at=ends_at,
    )
    db.session.add(ad)
    db.session.commit()
    return success_response(
        ad.to_dict(include_listing=True),
        message="Advertisement request submitted for admin approval. (No fee charged during development.)",
        status_code=201,
    )
