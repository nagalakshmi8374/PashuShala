import functools
import secrets
from datetime import datetime, timezone, timedelta
import jwt
from flask import current_app, g, request
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db
from app.utils.responses import APIError


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(password: str) -> str:
    return generate_password_hash(password, method="pbkdf2:sha256:260000")


def verify_password(password_hash: str | None, password: str) -> bool:
    if not password_hash:
        return False
    return check_password_hash(password_hash, password)


def create_access_token(user_id: str, session_id: str, active_role: str) -> tuple[str, datetime]:
    expires_at = utcnow() + timedelta(minutes=current_app.config["ACCESS_TOKEN_EXPIRES_MINUTES"])
    payload = {
        "sub": user_id,
        "sid": session_id,
        "role": active_role,
        "iat": int(utcnow().timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": secrets.token_hex(12),
    }
    token = jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm=current_app.config["JWT_ALGORITHM"])
    return token, expires_at


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(
            token,
            current_app.config["JWT_SECRET_KEY"],
            algorithms=[current_app.config["JWT_ALGORITHM"]],
        )
    except jwt.ExpiredSignatureError:
        raise APIError("Session expired. Please log in again.", 401, "TOKEN_EXPIRED")
    except jwt.InvalidTokenError:
        raise APIError("Invalid authentication token.", 401, "INVALID_TOKEN")


def _extract_token() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:].strip()
    cookie_token = request.cookies.get("fc_access_token")
    if cookie_token:
        return cookie_token
    return None


def load_current_user(optional: bool = False):
    from app.models.auth import User, Session

    token = _extract_token()
    if not token:
        if optional:
            g.current_user = None
            g.current_session = None
            g.active_role = None
            return None
        raise APIError("Authentication required.", 401, "UNAUTHORIZED")

    payload = decode_access_token(token)
    session = db.session.get(Session, payload.get("sid"))
    if not session or session.is_revoked:
        raise APIError("Session has been revoked. Please log in again.", 401, "SESSION_REVOKED")
    exp = session.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < utcnow():
        raise APIError("Session expired. Please log in again.", 401, "TOKEN_EXPIRED")

    user = db.session.get(User, payload.get("sub"))
    if not user or user.deleted_at is not None:
        raise APIError("Account not found.", 401, "UNAUTHORIZED")
    if user.status == "suspended":
        raise APIError("Your account has been suspended. Please contact support.", 403, "ACCOUNT_SUSPENDED")

    g.current_user = user
    g.current_session = session
    g.active_role = session.active_role or payload.get("role")
    return user


def auth_required(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        load_current_user(optional=False)
        return fn(*args, **kwargs)
    return wrapper


def auth_optional(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            load_current_user(optional=True)
        except APIError:
            g.current_user = None
            g.current_session = None
            g.active_role = None
        return fn(*args, **kwargs)
    return wrapper


def roles_required(*allowed_roles: str):
    """Enforce server-side role authorization based on verified user_roles table."""
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            user = load_current_user(optional=False)
            user_role_names = set(user.role_names)
            if not user_role_names.intersection(set(allowed_roles)):
                raise APIError(
                    "You do not have permission to access this resource.",
                    403,
                    "FORBIDDEN",
                )
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def admin_required(fn):
    return roles_required("admin", "super_admin")(fn)


def super_admin_required(fn):
    return roles_required("super_admin")(fn)


def seller_required(fn):
    return roles_required("seller", "admin", "super_admin")(fn)


def buyer_required(fn):
    return roles_required("buyer", "admin", "super_admin")(fn)
