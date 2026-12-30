import os
from datetime import timedelta
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _parse_bool(val: str | None, default: bool = False) -> bool:
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def _parse_origins(val: str | None) -> list[str]:
    if not val:
        return ["http://localhost:5173", "http://127.0.0.1:5173"]
    return [o.strip() for o in val.split(",") if o.strip()]


class BaseConfig:
    APP_ENV = os.getenv("APP_ENV", "development")
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-insecure-secret-key-change-in-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-only-jwt-secret-key-change-in-production")
    JWT_ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRES_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRES_MINUTES", "120"))
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=ACCESS_TOKEN_EXPIRES_MINUTES)

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'farmconnect_dev.db')}"
    )
    if SQLALCHEMY_DATABASE_URI.startswith("postgres://"):
        SQLALCHEMY_DATABASE_URI = SQLALCHEMY_DATABASE_URI.replace("postgres://", "postgresql://", 1)

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
    BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:5000")
    CORS_ALLOWED_ORIGINS = _parse_origins(os.getenv("CORS_ALLOWED_ORIGINS"))

    SESSION_COOKIE_SECURE = _parse_bool(os.getenv("SESSION_COOKIE_SECURE"), False)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")

    # External Providers
    OTP_PROVIDER = os.getenv("OTP_PROVIDER", "msg91")
    OTP_PROVIDER_KEY = os.getenv("OTP_PROVIDER_KEY", "")
    MSG91_AUTH_KEY = os.getenv("MSG91_AUTH_KEY", "") or os.getenv("OTP_PROVIDER_KEY", "")
    MSG91_TEMPLATE_ID = os.getenv("MSG91_TEMPLATE_ID", "")
    MSG91_SENDER_ID = os.getenv("MSG91_SENDER_ID", "")
    MSG91_OTP_URL = os.getenv("MSG91_OTP_URL", "https://control.msg91.com/api/v5/otp")
    OTP_EXPIRY_MINUTES = int(os.getenv("OTP_EXPIRY_MINUTES", "10"))
    OTP_MAX_ATTEMPTS = int(os.getenv("OTP_MAX_ATTEMPTS", "5"))

    EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "smtp")
    EMAIL_PROVIDER_KEY = os.getenv("EMAIL_PROVIDER_KEY", "")
    EMAIL_FROM = os.getenv("EMAIL_FROM", "no-reply@farmconnect.local")
    SMTP_HOST = os.getenv("SMTP_HOST", "")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_USE_TLS = _parse_bool(os.getenv("SMTP_USE_TLS"), True)
    SMTP_USE_SSL = _parse_bool(os.getenv("SMTP_USE_SSL"), False)

    SMS_PROVIDER = os.getenv("SMS_PROVIDER", "mock")
    SMS_PROVIDER_KEY = os.getenv("SMS_PROVIDER_KEY", "")

    PAYMENT_PROVIDER = os.getenv("PAYMENT_PROVIDER", "mock")
    PAYMENT_MODE = os.getenv("PAYMENT_MODE", "mock")
    PAYMENT_CLIENT_ID = os.getenv("PAYMENT_CLIENT_ID", "")
    PAYMENT_CLIENT_SECRET = os.getenv("PAYMENT_CLIENT_SECRET", "")
    PAYMENT_WEBHOOK_SECRET = os.getenv("PAYMENT_WEBHOOK_SECRET", "dev-mock-webhook-secret-local")

    STORAGE_PROVIDER = os.getenv("STORAGE_PROVIDER", "local")
    STORAGE_BUCKET = os.getenv("STORAGE_BUCKET", "")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, os.getenv("UPLOAD_FOLDER", "uploads"))
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "10")) * 1024 * 1024

    DEFAULT_COMMISSION_RATE = os.getenv("DEFAULT_COMMISSION_RATE", "0.00")
    DEFAULT_CANCELLATION_FEE_INR = os.getenv("DEFAULT_CANCELLATION_FEE_INR", "500.00")
    ALLOW_DEV_SEED = _parse_bool(os.getenv("ALLOW_DEV_SEED"), True)
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    APP_ENV = "development"


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    APP_ENV = "testing"
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    OTP_PROVIDER = "mock"
    EMAIL_PROVIDER = "mock"
    PAYMENT_PROVIDER = "mock"
    PAYMENT_MODE = "mock"
    PAYMENT_WEBHOOK_SECRET = "test-webhook-secret"
    JWT_SECRET_KEY = "test-jwt-secret-key-at-least-32-bytes-long"
    SECRET_KEY = "test-secret-key-at-least-32-bytes-long"
    ALLOW_DEV_SEED = True


class ProductionConfig(BaseConfig):
    DEBUG = False
    APP_ENV = "production"
    SESSION_COOKIE_SECURE = True
    ALLOW_DEV_SEED = False

    @classmethod
    def validate(cls) -> None:
        errors = []
        if not os.getenv("SECRET_KEY") or "dev-only" in os.getenv("SECRET_KEY", ""):
            errors.append("SECRET_KEY must be set to a strong unique secret in production.")
        if not os.getenv("JWT_SECRET_KEY") or "dev-only" in os.getenv("JWT_SECRET_KEY", ""):
            errors.append("JWT_SECRET_KEY must be set to a strong unique secret in production.")
        if not os.getenv("DATABASE_URL") or os.getenv("DATABASE_URL", "").startswith("sqlite"):
            errors.append("DATABASE_URL must point to PostgreSQL in production.")
        if cls.PAYMENT_MODE.lower() == "mock" or cls.PAYMENT_PROVIDER.lower() == "mock":
            errors.append("PAYMENT_MODE/PAYMENT_PROVIDER cannot be 'mock' in production.")
        if cls.OTP_PROVIDER.lower() == "mock":
            errors.append("OTP_PROVIDER cannot be 'mock' in production.")
        elif cls.OTP_PROVIDER.lower() == "msg91":
            if not cls.MSG91_AUTH_KEY or not cls.MSG91_TEMPLATE_ID:
                errors.append("MSG91_AUTH_KEY and MSG91_TEMPLATE_ID are required in production.")
        if not cls.PAYMENT_CLIENT_ID or not cls.PAYMENT_CLIENT_SECRET or not cls.PAYMENT_WEBHOOK_SECRET:
            errors.append("Payment provider credentials and webhook secret are required in production.")
        if errors:
            raise RuntimeError("Production configuration invalid:\n- " + "\n- ".join(errors))


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(env_name: str | None = None):
    name = (env_name or os.getenv("APP_ENV", "development")).lower()
    cfg = CONFIG_MAP.get(name, DevelopmentConfig)
    if name == "production":
        cfg.validate()
    return cfg
