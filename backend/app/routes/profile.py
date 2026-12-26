from flask import Blueprint, g, request
from app.extensions import db
from app.models import Address, SellerPaymentAccount, UserProfile, VerificationRecord
from app.providers import get_payment_provider
from app.utils.auth import auth_required, seller_required
from app.utils.responses import APIError, success_response
from app.utils.security import sanitize_text, validate_email
from app.utils.uploads import save_uploaded_image

profile_bp = Blueprint("profile", __name__, url_prefix="/api/v1/profile")


@profile_bp.get("")
@auth_required
def get_profile():
    user = g.current_user
    verifs = VerificationRecord.query.filter_by(user_id=user.id).order_by(VerificationRecord.created_at.desc()).all()
    pay_acct = SellerPaymentAccount.query.filter_by(seller_id=user.id).first()
    return success_response({
        "user": user.to_dict(include_private=True),
        "addresses": [a.to_dict() for a in user.addresses],
        "verifications": [v.to_dict() for v in verifs],
        "payment_account": pay_acct.to_dict() if pay_acct else None,
    })


@profile_bp.patch("")
@auth_required
def update_profile():
    user = g.current_user
    data = request.get_json(silent=True) or {}

    if "full_name" in data:
        name = sanitize_text(data["full_name"], 120)
        if len(name) < 2:
            raise APIError("Full name must be at least 2 characters.", 400, "VALIDATION_ERROR")
        user.full_name = name
    if "email" in data and data["email"]:
        user.email = validate_email(data["email"])
    if "preferred_language" in data and data["preferred_language"] in ("en", "te", "hi"):
        user.preferred_language = data["preferred_language"]

    prof = user.profile
    if not prof:
        prof = UserProfile(user_id=user.id)
        db.session.add(prof)
        db.session.flush()

    text_fields = {
        "bio": 1000,
        "state": 80,
        "district": 80,
        "city": 100,
        "postal_code": 10,
        "farm_name": 160,
        "farm_description": 2000,
        "business_type": 60,
        "seller_policies": 2000,
        "operating_hours": 120,
    }
    for field, max_len in text_fields.items():
        if field in data:
            setattr(prof, field, sanitize_text(data[field], max_len) or None)

    if "years_of_experience" in data and data["years_of_experience"] not in (None, ""):
        prof.years_of_experience = max(0, int(data["years_of_experience"]))
    if "animal_categories" in data and isinstance(data["animal_categories"], list):
        prof.animal_categories = [sanitize_text(x, 60) for x in data["animal_categories"][:20]]
    if "privacy_show_phone" in data:
        prof.privacy_show_phone = bool(data["privacy_show_phone"])
    if "privacy_show_email" in data:
        prof.privacy_show_email = bool(data["privacy_show_email"])

    db.session.commit()
    return success_response({"user": user.to_dict(include_private=True)}, message="Profile updated successfully.")


@profile_bp.post("/avatar")
@auth_required
def upload_avatar():
    if "file" not in request.files:
        raise APIError("Image file is required.", 400, "INVALID_FILE")
    saved = save_uploaded_image(request.files["file"], subfolder="avatars")
    user = g.current_user
    if not user.profile:
        user.profile = UserProfile(user_id=user.id)
        db.session.add(user.profile)
    user.profile.avatar_url = saved["url"]
    db.session.commit()
    return success_response({"avatar_url": saved["url"]}, message="Profile photo updated.")


@profile_bp.get("/addresses")
@auth_required
def list_addresses():
    addrs = Address.query.filter_by(user_id=g.current_user.id).order_by(Address.is_default.desc(), Address.created_at.desc()).all()
    return success_response([a.to_dict() for a in addrs])


@profile_bp.post("/addresses")
@auth_required
def create_address():
    data = request.get_json(silent=True) or {}
    required = ["recipient_name", "address_line", "city", "district", "state", "postal_code"]
    missing = {f: "Required field" for f in required if not sanitize_text(data.get(f))}
    if missing:
        raise APIError("Please complete all required address fields.", 400, "VALIDATION_ERROR", missing)

    if data.get("is_default"):
        Address.query.filter_by(user_id=g.current_user.id).update({"is_default": False})

    addr = Address(
        user_id=g.current_user.id,
        label=sanitize_text(data.get("label", "Home"), 60),
        recipient_name=sanitize_text(data["recipient_name"], 120),
        phone=sanitize_text(data.get("phone"), 15) or None,
        address_line=sanitize_text(data["address_line"], 500),
        city=sanitize_text(data["city"], 100),
        district=sanitize_text(data["district"], 80),
        state=sanitize_text(data["state"], 80),
        postal_code=sanitize_text(data["postal_code"], 10),
        is_default=bool(data.get("is_default", False)),
    )
    db.session.add(addr)
    db.session.commit()
    return success_response(addr.to_dict(), message="Address saved.", status_code=201)


@profile_bp.patch("/addresses/<addr_id>")
@auth_required
def update_address(addr_id: str):
    addr = Address.query.filter_by(id=addr_id, user_id=g.current_user.id).first()
    if not addr:
        raise APIError("Address not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    if data.get("is_default"):
        Address.query.filter_by(user_id=g.current_user.id).update({"is_default": False})
    for f in ("label", "recipient_name", "phone", "address_line", "city", "district", "state", "postal_code"):
        if f in data:
            setattr(addr, f, sanitize_text(data[f], 500))
    if "is_default" in data:
        addr.is_default = bool(data["is_default"])
    db.session.commit()
    return success_response(addr.to_dict(), message="Address updated.")


@profile_bp.delete("/addresses/<addr_id>")
@auth_required
def delete_address(addr_id: str):
    addr = Address.query.filter_by(id=addr_id, user_id=g.current_user.id).first()
    if not addr:
        raise APIError("Address not found.", 404, "NOT_FOUND")
    db.session.delete(addr)
    db.session.commit()
    return success_response(None, message="Address removed.")


@profile_bp.post("/seller-verification")
@seller_required
def submit_seller_verification():
    data = request.get_json(silent=True) or {}
    user = g.current_user
    doc_type = sanitize_text(data.get("document_type", "aadhaar_masked"), 60)
    doc_num = sanitize_text(data.get("document_number"), 60)
    masked = f"XXXX-{doc_num[-4:]}" if len(doc_num) >= 4 else "XXXX-DEMO"
    farm_addr = sanitize_text(data.get("farm_address_summary"), 500)

    rec = VerificationRecord(
        user_id=user.id,
        verification_type="seller_identity",
        document_type=doc_type,
        document_number_masked=masked,
        farm_address_summary=farm_addr,
        status="pending",
    )
    db.session.add(rec)
    if user.profile:
        user.profile.seller_verification_status = "pending"
    db.session.commit()
    return success_response(rec.to_dict(), message="Verification request submitted for admin review.", status_code=201)


@profile_bp.post("/payment-onboarding")
@seller_required
def submit_payment_onboarding():
    data = request.get_json(silent=True) or {}
    user = g.current_user
    provider = get_payment_provider()
    res = provider.create_seller_account(user.id, data)

    acct = SellerPaymentAccount.query.filter_by(seller_id=user.id).first()
    if not acct:
        acct = SellerPaymentAccount(seller_id=user.id)
        db.session.add(acct)

    acct.provider = provider.name
    acct.provider_account_id = res.get("provider_account_id")
    acct.account_holder_name = sanitize_text(data.get("account_holder_name", user.full_name), 120)
    acct.bank_name = sanitize_text(data.get("bank_name", "Demo Bank"), 120)
    raw_acc = sanitize_text(data.get("account_number", "00001234"), 30)
    acct.account_number_masked = f"XXXXXX{raw_acc[-4:]}" if len(raw_acc) >= 4 else "XXXXXX0000"
    acct.ifsc_code = sanitize_text(data.get("ifsc_code", "DEMO0001234"), 20).upper()
    acct.upi_id_masked = sanitize_text(data.get("upi_id"), 80) or None
    acct.onboarding_status = res.get("onboarding_status", "verified_mock")
    acct.is_mock = provider.is_mock

    if user.profile:
        user.profile.payment_onboarding_status = acct.onboarding_status
    db.session.commit()
    return success_response(acct.to_dict(), message="Payment onboarding saved.")
