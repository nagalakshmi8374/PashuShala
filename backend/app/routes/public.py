import os
from flask import Blueprint, current_app, send_from_directory, request
from sqlalchemy import text
from app.extensions import db
from app.models import ContactInquiry, Listing, PlatformSetting, Review, User
from app.utils.responses import APIError, success_response
from app.utils.security import check_rate_limit, sanitize_text, validate_email, validate_mobile

public_bp = Blueprint("public", __name__, url_prefix="/api/v1")


@public_bp.get("/health")
def health():
    db_status = "ok"
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
    return success_response({
        "status": "ok" if db_status == "ok" else "degraded",
        "database": db_status,
        "environment": current_app.config.get("APP_ENV"),
        "payment_mode": current_app.config.get("PAYMENT_MODE"),
        "otp_provider": current_app.config.get("OTP_PROVIDER"),
    })


@public_bp.get("/config/public")
def public_config():
    settings = {s.key: s.value for s in PlatformSetting.query.filter_by(is_public=True).all()}
    return success_response({
        "platform_name": settings.get("platform_name", "FarmConnect"),
        "tagline": "Connecting Farmers. Empowering Rural Trade.",
        "currency": "INR",
        "commission_rate": settings.get("commission_rate", current_app.config.get("DEFAULT_COMMISSION_RATE", "0.00")),
        "cancellation_fee_inr": settings.get("cancellation_fee_inr", current_app.config.get("DEFAULT_CANCELLATION_FEE_INR", "500.00")),
        "payment_mode": current_app.config.get("PAYMENT_MODE", "mock"),
        "otp_provider": current_app.config.get("OTP_PROVIDER", "msg91"),
        "is_mock_payment": current_app.config.get("PAYMENT_MODE", "mock") == "mock",
        "is_mock_otp": current_app.config.get("OTP_PROVIDER", "msg91") == "mock",
        "supported_regions": ["Andhra Pradesh", "Telangana", "Karnataka", "Tamil Nadu", "Maharashtra", "Gujarat", "Punjab", "Rajasthan"],
        "contact_email": settings.get("contact_email", "support@farmconnect.in"),
        "contact_phone": settings.get("contact_phone", "+91-40-0000-0000"),
    })


@public_bp.get("/stats/public")
def public_stats():
    """Return real database-backed public marketplace counts (no fabricated numbers)."""
    active_listings = Listing.query.filter(Listing.status == "active", Listing.deleted_at.is_(None)).count()
    total_farmers = User.query.filter(User.status == "active", User.deleted_at.is_(None)).count()
    return success_response({
        "active_listings": active_listings,
        "registered_members": total_farmers,
        "commission_percent": 0,
        "seller_share_percent": 100,
        "note": "Counts reflect actual records in the database.",
    })


@public_bp.get("/testimonials")
def testimonials():
    reviews = (
        Review.query.filter_by(status="approved", direction="buyer_to_seller")
        .order_by(Review.rating.desc(), Review.created_at.desc())
        .limit(6)
        .all()
    )
    return success_response([r.to_dict() for r in reviews])


@public_bp.post("/contact")
def contact_submit():
    check_rate_limit("contact", limit=10, window_seconds=60)
    data = request.get_json(silent=True) or {}
    name = sanitize_text(data.get("name"), 120)
    subject = sanitize_text(data.get("subject"), 180)
    message = sanitize_text(data.get("message"), 2000)
    if not name or not subject or not message:
        raise APIError("Name, subject, and message are required.", 400, "VALIDATION_ERROR")

    email = validate_email(data.get("email")) if data.get("email") else None
    mobile = validate_mobile(data.get("mobile")) if data.get("mobile") else None

    inq = ContactInquiry(name=name, email=email, mobile=mobile, subject=subject, message=message)
    db.session.add(inq)
    db.session.commit()
    return success_response({"id": inq.id}, message="Thank you! Our support team has received your message.", status_code=201)


@public_bp.get("/uploads/<subfolder>/<filename>")
def serve_upload(subfolder: str, filename: str):
    if subfolder not in ("listings", "avatars", "complaints", "messages"):
        raise APIError("Invalid upload folder.", 404, "NOT_FOUND")
    safe_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], subfolder)
    return send_from_directory(safe_dir, filename)
