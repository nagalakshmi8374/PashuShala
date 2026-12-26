import re
import time
from collections import defaultdict
from threading import Lock
from flask import request
from app.utils.responses import APIError

MOBILE_REGEX = re.compile(r"^[6-9]\d{9}$")
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
POSTAL_REGEX = re.compile(r"^\d{6}$")

_rate_lock = Lock()
_rate_buckets: dict[str, list[float]] = defaultdict(list)


def normalize_mobile(mobile: str | None) -> str:
    if not mobile:
        return ""
    digits = re.sub(r"\D", "", str(mobile))
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    return digits


def validate_mobile(mobile: str | None) -> str:
    normalized = normalize_mobile(mobile)
    if not MOBILE_REGEX.match(normalized):
        raise APIError(
            "Enter a valid 10-digit Indian mobile number.",
            400,
            "VALIDATION_ERROR",
            field_errors={"mobile": "Must be a valid 10-digit Indian mobile number starting with 6-9."},
        )
    return normalized


def validate_email(email: str | None) -> str | None:
    if not email:
        return None
    cleaned = email.strip().lower()
    if not EMAIL_REGEX.match(cleaned):
        raise APIError(
            "Enter a valid email address.",
            400,
            "VALIDATION_ERROR",
            field_errors={"email": "Invalid email format."},
        )
    return cleaned


def sanitize_text(value: str | None, max_len: int = 5000) -> str:
    if value is None:
        return ""
    cleaned = str(value).replace("\x00", "").strip()
    return cleaned[:max_len]


def check_rate_limit(key: str, limit: int = 20, window_seconds: int = 60) -> None:
    """In-memory rate limiter suitable for single-node dev/MVP; use Redis in multi-node production."""
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "local").split(",")[0].strip()
    bucket_key = f"{key}:{ip}"
    now = time.time()
    cutoff = now - window_seconds
    with _rate_lock:
        timestamps = [t for t in _rate_buckets[bucket_key] if t > cutoff]
        if len(timestamps) >= limit:
            raise APIError("Too many requests. Please wait a moment and try again.", 429, "RATE_LIMITED")
        timestamps.append(now)
        _rate_buckets[bucket_key] = timestamps


def reset_rate_limits() -> None:
    with _rate_lock:
        _rate_buckets.clear()
