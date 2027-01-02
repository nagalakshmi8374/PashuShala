import hashlib
import secrets
from datetime import timedelta, timezone
from flask import Blueprint, current_app, g, make_response, request
from app.extensions import db
from app.models import EmailOTPRequest, NotificationPreference, OTPRequest, PasswordResetToken, Role, Session, User, UserProfile, UserRole
from app.providers import get_email_provider, get_otp_provider
from app.utils.audit import log_audit
from app.utils.auth import auth_required, create_access_token, hash_password, utcnow, verify_password
from app.utils.notifications import create_notification
from app.utils.responses import APIError, success_response
from app.utils.security import check_rate_limit, sanitize_text, validate_email, validate_mobile

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")

PUBLIC_ASSIGNABLE_ROLES = {"buyer", "seller"}


def _ensure_role(user: User, role_name: str) -> Role:
    role = Role.query.filter_by(name=role_name).first()
    if not role:
        role = Role(name=role_name, description=f"{role_name.replace('_', ' ').title()} role")
        db.session.add(role)
        db.session.flush()
    existing = UserRole.query.filter_by(user_id=user.id, role_id=role.id).first()
    if existing:
        existing.is_active = True
    else:
        db.session.add(UserRole(user_id=user.id, role_id=role.id, is_active=True))
    return role


def _create_session_response(user: User, active_role: str | None = None, message: str = "Authenticated successfully.", status_code: int = 200):
    roles = user.role_names
    chosen_role = active_role if active_role in roles else (roles[0] if roles else "buyer")
    expires_at = utcnow() + timedelta(minutes=current_app.config["ACCESS_TOKEN_EXPIRES_MINUTES"])
    session = Session(
        user_id=user.id,
        active_role=chosen_role,
        expires_at=expires_at,
        ip_address=request.remote_addr,
        user_agent=(request.user_agent.string or "")[:250],
    )
    db.session.add(session)
    user.last_login_at = utcnow()
    db.session.commit()

    token, _ = create_access_token(user.id, session.id, chosen_role)
    resp, code = success_response(
        {
            "token": token,
            "active_role": chosen_role,
            "user": user.to_dict(include_private=True),
            "expires_at": expires_at.isoformat(),
        },
        message=message,
        status_code=status_code,
    )
    response = make_response(resp, code)
    response.set_cookie(
        "fc_access_token",
        token,
        httponly=True,
        secure=current_app.config.get("SESSION_COOKIE_SECURE", False),
        samesite=current_app.config.get("SESSION_COOKIE_SAMESITE", "Lax"),
        max_age=current_app.config["ACCESS_TOKEN_EXPIRES_MINUTES"] * 60,
    )
    return response


@auth_bp.post("/register")
def register():
    check_rate_limit("register", limit=15, window_seconds=60)
    data = request.get_json(silent=True) or {}

    full_name = sanitize_text(data.get("full_name"), 120)
    mobile = validate_mobile(data.get("mobile"))
    email = validate_email(data.get("email")) if data.get("email") else None
    password = data.get("password") or ""
    preferred_role = str(data.get("role", "buyer")).lower()
    state = sanitize_text(data.get("state", "Telangana"), 80)
    district = sanitize_text(data.get("district", ""), 80)
    city = sanitize_text(data.get("city", ""), 100)
    terms_accepted = bool(data.get("terms_accepted"))
    privacy_accepted = bool(data.get("privacy_accepted"))

    field_errors = {}
    if len(full_name) < 2:
        field_errors["full_name"] = "Full name is required (at least 2 characters)."
    if not terms_accepted:
        field_errors["terms_accepted"] = "You must accept the Terms & Conditions."
    if not privacy_accepted:
        field_errors["privacy_accepted"] = "You must accept the Privacy Policy."
    if password and len(password) < 8:
        field_errors["password"] = "Password must be at least 8 characters."
    if field_errors:
        raise APIError("Please fix the highlighted fields.", 400, "VALIDATION_ERROR", field_errors)

    if User.query.filter_by(mobile=mobile).first():
        raise APIError("An account with this mobile number already exists.", 409, "DUPLICATE_MOBILE")
    if email and User.query.filter_by(email=email).first():
        raise APIError("An account with this email address already exists.", 409, "DUPLICATE_EMAIL")

    user = User(
        full_name=full_name,
        mobile=mobile,
        email=email,
        password_hash=hash_password(password) if password else None,
        status="active",
        terms_accepted=True,
        privacy_accepted=True,
        terms_accepted_at=utcnow(),
        preferred_language=sanitize_text(data.get("preferred_language", "en"), 10),
    )
    db.session.add(user)
    db.session.flush()

    profile = UserProfile(
        user_id=user.id,
        state=state or None,
        district=district or None,
        city=city or None,
        farm_name=sanitize_text(data.get("farm_name"), 160) if preferred_role in ("seller", "both") else None,
    )
    db.session.add(profile)
    db.session.add(NotificationPreference(user_id=user.id))

    # Never allow normal registration to self-assign admin privileges
    if preferred_role == "both":
        _ensure_role(user, "buyer")
        _ensure_role(user, "seller")
        active_role = "buyer"
    elif preferred_role == "seller":
        _ensure_role(user, "seller")
        active_role = "seller"
    else:
        _ensure_role(user, "buyer")
        active_role = "buyer"

    create_notification(
        user.id,
        "welcome",
        "Welcome to FarmConnect",
        "Your account is ready. Complete your profile and explore India's trusted agricultural marketplace.",
        link=f"/{active_role}/profile",
    )

    db.session.commit()
    return _create_session_response(user, active_role=active_role, message="Registration successful.", status_code=201)


@auth_bp.post("/request-otp")
def request_otp():
    check_rate_limit("request_otp", limit=10, window_seconds=60)
    data = request.get_json(silent=True) or {}
    mobile = validate_mobile(data.get("mobile"))
    purpose = sanitize_text(data.get("purpose", "login"), 30)

    user = User.query.filter_by(mobile=mobile).filter(User.deleted_at.is_(None)).first()
    if not user:
        raise APIError("This mobile number is not registered. Please register first.", 404, "MOBILE_NOT_REGISTERED")
    if user.status == "suspended":
        raise APIError("Your account has been suspended. Please contact support.", 403, "ACCOUNT_SUSPENDED")

    otp_code = f"{secrets.randbelow(900000) + 100000}"
    provider = get_otp_provider()
    try:
        result = provider.send_otp(mobile, otp_code, purpose=purpose)
    except RuntimeError as exc:
        raise APIError(str(exc), 503, "OTP_DELIVERY_FAILED") from exc

    otp_req = OTPRequest(
        mobile=mobile,
        purpose=purpose,
        code_hash=hash_password(otp_code),
        provider=provider.name,
        expires_at=utcnow() + timedelta(minutes=current_app.config["OTP_EXPIRY_MINUTES"]),
        max_attempts=current_app.config["OTP_MAX_ATTEMPTS"],
    )
    db.session.add(otp_req)
    db.session.commit()

    payload = {
        "mobile": mobile,
        "provider": provider.name,
        "is_mock": result.get("is_mock", False),
        "expires_in_minutes": current_app.config["OTP_EXPIRY_MINUTES"],
    }
    if result.get("is_mock") and current_app.config.get("APP_ENV") != "production":
        payload["dev_otp"] = result.get("debug_code")
    return success_response(payload, message="OTP sent to your registered mobile number.")


@auth_bp.post("/verify-otp")
def verify_otp():
    check_rate_limit("verify_otp", limit=15, window_seconds=60)
    data = request.get_json(silent=True) or {}
    mobile = validate_mobile(data.get("mobile"))
    otp = sanitize_text(data.get("otp"), 10)
    preferred_role = str(data.get("role", "buyer")).lower()

    if not otp or not otp.isdigit() or len(otp) != 6:
        raise APIError("Enter a valid 6-digit OTP.", 400, "INVALID_OTP")

    user = User.query.filter_by(mobile=mobile).filter(User.deleted_at.is_(None)).first()
    if not user:
        raise APIError("This mobile number is not registered. Please register first.", 404, "MOBILE_NOT_REGISTERED")
    if user.status == "suspended":
        raise APIError("Your account has been suspended. Please contact support.", 403, "ACCOUNT_SUSPENDED")

    otp_req = (
        OTPRequest.query.filter_by(mobile=mobile, is_used=False)
        .order_by(OTPRequest.created_at.desc())
        .first()
    )
    if not otp_req:
        raise APIError("No active OTP request found. Please request a new OTP.", 400, "OTP_NOT_FOUND")

    exp = otp_req.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < utcnow():
        otp_req.is_used = True
        db.session.commit()
        raise APIError("OTP has expired. Please request a new one.", 400, "OTP_EXPIRED")

    if otp_req.attempts >= otp_req.max_attempts:
        otp_req.is_used = True
        db.session.commit()
        raise APIError("Maximum OTP attempts exceeded. Please request a new OTP.", 429, "OTP_LOCKED")

    otp_req.attempts += 1
    if not verify_password(otp_req.code_hash, otp):
        db.session.commit()
        remaining = max(0, otp_req.max_attempts - otp_req.attempts)
        raise APIError(f"Incorrect OTP. {remaining} attempt(s) remaining.", 400, "OTP_INVALID")

    otp_req.is_used = True
    user.is_mobile_verified = True
    if not user.role_names:
        _ensure_role(user, "buyer")

    db.session.commit()
    target_role = "admin" if user.has_role("admin") or user.has_role("super_admin") else (preferred_role if preferred_role in user.role_names else user.role_names[0])
    return _create_session_response(user, active_role=target_role, message="OTP verified successfully.")


@auth_bp.post("/request-email-otp")
def request_email_otp():
    check_rate_limit("request_email_otp", limit=10, window_seconds=60)
    data = request.get_json(silent=True) or {}
    email = validate_email(data.get("email"))
    if not email:
        raise APIError("Please enter a valid registered email address.", 400, "VALIDATION_ERROR")

    user = User.query.filter_by(email=email).filter(User.deleted_at.is_(None)).first()
    if not user:
        raise APIError("This email address is not registered. Please register first.", 404, "EMAIL_NOT_REGISTERED")
    if user.status == "suspended":
        raise APIError("Your account has been suspended. Please contact support.", 403, "ACCOUNT_SUSPENDED")

    otp_code = f"{secrets.randbelow(900000) + 100000}"
    expiry_minutes = current_app.config["OTP_EXPIRY_MINUTES"]
    provider = get_email_provider()
    subject = "Your FarmConnect login verification code"
    body = (
        f"Hello {user.full_name},\n\n"
        f"Your 6-digit verification code to sign in to FarmConnect is: {otp_code}\n\n"
        f"This code expires in {expiry_minutes} minutes. Do not share this code with anyone.\n\n"
        "If you did not request this login, you can safely ignore this email.\n\n"
        "— FarmConnect"
    )
    try:
        result = provider.send_email(email, subject, body)
    except RuntimeError as exc:
        raise APIError(str(exc), 503, "EMAIL_DELIVERY_FAILED") from exc

    email_otp_req = EmailOTPRequest(
        email=email,
        purpose="email_login",
        code_hash=hash_password(otp_code),
        provider=provider.name,
        expires_at=utcnow() + timedelta(minutes=expiry_minutes),
        max_attempts=current_app.config["OTP_MAX_ATTEMPTS"],
    )
    db.session.add(email_otp_req)
    db.session.commit()

    payload = {
        "email": email,
        "provider": provider.name,
        "is_mock": result.get("is_mock", False),
        "expires_in_minutes": expiry_minutes,
    }
    if result.get("is_mock") and current_app.config.get("APP_ENV") != "production":
        payload["dev_otp"] = otp_code
    return success_response(payload, message="Verification code sent to your registered email address.")


@auth_bp.post("/verify-email-otp")
def verify_email_otp():
    check_rate_limit("verify_email_otp", limit=15, window_seconds=60)
    data = request.get_json(silent=True) or {}
    email = validate_email(data.get("email"))
    otp = sanitize_text(data.get("otp"), 10)
    preferred_role = str(data.get("role", "buyer")).lower()

    if not email:
        raise APIError("Please enter a valid registered email address.", 400, "VALIDATION_ERROR")
    if not otp or not otp.isdigit() or len(otp) != 6:
        raise APIError("Enter a valid 6-digit verification code.", 400, "INVALID_OTP")

    user = User.query.filter_by(email=email).filter(User.deleted_at.is_(None)).first()
    if not user:
        raise APIError("This email address is not registered. Please register first.", 404, "EMAIL_NOT_REGISTERED")
    if user.status == "suspended":
        raise APIError("Your account has been suspended. Please contact support.", 403, "ACCOUNT_SUSPENDED")

    otp_req = (
        EmailOTPRequest.query.filter_by(email=email, is_used=False)
        .order_by(EmailOTPRequest.created_at.desc())
        .first()
    )
    if not otp_req:
        raise APIError("No active verification code found. Please request a new code.", 400, "OTP_NOT_FOUND")

    exp = otp_req.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < utcnow():
        otp_req.is_used = True
        db.session.commit()
        raise APIError("Verification code has expired. Please request a new one.", 400, "OTP_EXPIRED")

    if otp_req.attempts >= otp_req.max_attempts:
        otp_req.is_used = True
        db.session.commit()
        raise APIError("Maximum verification attempts exceeded. Please request a new code.", 429, "OTP_LOCKED")

    otp_req.attempts += 1
    if not verify_password(otp_req.code_hash, otp):
        db.session.commit()
        remaining = max(0, otp_req.max_attempts - otp_req.attempts)
        raise APIError(f"Incorrect verification code. {remaining} attempt(s) remaining.", 400, "OTP_INVALID")

    otp_req.is_used = True
    user.is_email_verified = True
    if not user.role_names:
        _ensure_role(user, "buyer")

    if user.has_role("admin") or user.has_role("super_admin"):
        log_audit(
            action="admin_login",
            resource_type="user",
            resource_id=user.id,
            actor_id=user.id,
            actor_role="admin",
            ip_address=request.remote_addr,
        )
        target_role = "admin"
    else:
        target_role = preferred_role if preferred_role in user.role_names else user.role_names[0]

    db.session.commit()
    return _create_session_response(user, active_role=target_role, message="Email verified successfully.")


@auth_bp.post("/login")
def login():
    check_rate_limit("login", limit=20, window_seconds=60)
    data = request.get_json(silent=True) or {}
    identifier = sanitize_text(data.get("identifier") or data.get("email") or data.get("mobile"), 180)
    password = data.get("password") or ""

    if not identifier or not password:
        raise APIError("Email/mobile and password are required.", 400, "VALIDATION_ERROR")

    user = None
    if "@" in identifier:
        user = User.query.filter_by(email=identifier.lower()).first()
    else:
        digits = "".join(ch for ch in identifier if ch.isdigit())
        if digits.startswith("91") and len(digits) == 12:
            digits = digits[2:]
        user = User.query.filter_by(mobile=digits).first()

    if not user or not verify_password(user.password_hash, password):
        raise APIError("Invalid credentials. Please check your details and try again.", 401, "INVALID_CREDENTIALS")

    if user.status == "suspended":
        raise APIError("Your account has been suspended. Please contact support.", 403, "ACCOUNT_SUSPENDED")

    if user.has_role("admin") or user.has_role("super_admin"):
        log_audit(
            action="admin_login",
            resource_type="user",
            resource_id=user.id,
            actor_id=user.id,
            actor_role="admin",
            ip_address=request.remote_addr,
        )
        default_role = "admin"
    else:
        default_role = user.role_names[0] if user.role_names else "buyer"

    return _create_session_response(user, active_role=default_role, message="Login successful.")


@auth_bp.post("/logout")
@auth_required
def logout():
    if g.current_session:
        g.current_session.is_revoked = True
        db.session.commit()
    resp, code = success_response(None, message="Logged out successfully.")
    response = make_response(resp, code)
    response.delete_cookie("fc_access_token")
    return response


@auth_bp.get("/me")
@auth_required
def me():
    return success_response({
        "user": g.current_user.to_dict(include_private=True),
        "active_role": g.active_role,
    })


@auth_bp.post("/activate-role")
@auth_required
def activate_role():
    data = request.get_json(silent=True) or {}
    role_name = str(data.get("role", "")).lower().strip()
    if role_name not in PUBLIC_ASSIGNABLE_ROLES:
        raise APIError("Only 'buyer' or 'seller' roles can be self-activated.", 403, "ROLE_NOT_ALLOWED")

    user = g.current_user
    _ensure_role(user, role_name)
    if role_name == "seller" and user.profile and data.get("farm_name"):
        user.profile.farm_name = sanitize_text(data.get("farm_name"), 160)
    db.session.commit()

    return _create_session_response(user, active_role=role_name, message=f"{role_name.title()} role activated.")


@auth_bp.post("/switch-role")
@auth_required
def switch_role():
    data = request.get_json(silent=True) or {}
    role_name = str(data.get("role", "")).lower().strip()
    user = g.current_user

    if role_name == "admin" and (user.has_role("admin") or user.has_role("super_admin")):
        pass
    elif role_name not in user.role_names:
        raise APIError(
            f"The '{role_name}' role is not active on your account. Please activate it first.",
            403,
            "ROLE_NOT_ACTIVATED",
        )

    g.current_session.active_role = role_name
    db.session.commit()
    token, expires_at = create_access_token(user.id, g.current_session.id, role_name)
    resp, code = success_response(
        {
            "token": token,
            "active_role": role_name,
            "user": user.to_dict(include_private=True),
            "expires_at": expires_at.isoformat(),
        },
        message=f"Switched to {role_name.title()} dashboard.",
    )
    response = make_response(resp, code)
    response.set_cookie(
        "fc_access_token",
        token,
        httponly=True,
        secure=current_app.config.get("SESSION_COOKIE_SECURE", False),
        samesite=current_app.config.get("SESSION_COOKIE_SAMESITE", "Lax"),
        max_age=current_app.config["ACCESS_TOKEN_EXPIRES_MINUTES"] * 60,
    )
    return response


@auth_bp.post("/forgot-password")
def forgot_password():
    check_rate_limit("forgot_password", limit=8, window_seconds=60)
    data = request.get_json(silent=True) or {}
    email = validate_email(data.get("email"))
    if not email:
        raise APIError("Email address is required.", 400, "VALIDATION_ERROR")

    user = User.query.filter_by(email=email).first()
    dev_token = None
    if user:
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        db.session.add(PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=utcnow() + timedelta(hours=1),
        ))
        db.session.commit()
        get_email_provider().send_email(
            email,
            "Reset your FarmConnect password",
            f"Use this reset token within 1 hour: {raw_token}",
        )
        if current_app.config.get("APP_ENV") != "production":
            dev_token = raw_token

    payload = {"sent": True}
    if dev_token:
        payload["dev_reset_token"] = dev_token
        payload["notice"] = "Development mock email provider active."
    return success_response(payload, message="If an account matches that email, reset instructions have been sent.")


@auth_bp.post("/reset-password")
def reset_password():
    data = request.get_json(silent=True) or {}
    raw_token = sanitize_text(data.get("token"), 200)
    new_password = data.get("new_password") or ""
    if not raw_token or len(new_password) < 8:
        raise APIError("Valid reset token and password (minimum 8 characters) are required.", 400, "VALIDATION_ERROR")

    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    rec = PasswordResetToken.query.filter_by(token_hash=token_hash, is_used=False).first()
    if not rec:
        raise APIError("Invalid or already used reset token.", 400, "INVALID_TOKEN")
    exp = rec.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < utcnow():
        raise APIError("Reset token has expired.", 400, "TOKEN_EXPIRED")

    user = db.session.get(User, rec.user_id)
    if not user:
        raise APIError("User not found.", 404, "NOT_FOUND")
    user.password_hash = hash_password(new_password)
    rec.is_used = True
    # Revoke old sessions
    Session.query.filter_by(user_id=user.id, is_revoked=False).update({"is_revoked": True})
    db.session.commit()
    return success_response(None, message="Password updated. Please log in with your new password.")



