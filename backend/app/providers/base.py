import hashlib
import hmac
import secrets
import uuid
from abc import ABC, abstractmethod
from decimal import Decimal
from app.utils.money import to_decimal, fmt_money


class BaseOTPProvider(ABC):
    name: str = "base"

    @abstractmethod
    def send_otp(self, mobile: str, code: str, purpose: str = "login") -> dict:
        pass


class BaseEmailProvider(ABC):
    name: str = "base"

    @abstractmethod
    def send_email(self, to_email: str, subject: str, body: str) -> dict:
        pass


class BaseSMSProvider(ABC):
    name: str = "base"

    @abstractmethod
    def send_sms(self, mobile: str, message: str) -> dict:
        pass


class BaseStorageProvider(ABC):
    name: str = "base"

    @abstractmethod
    def get_public_url(self, storage_key: str) -> str:
        pass


class BasePaymentProvider(ABC):
    name: str = "base"
    is_mock: bool = False

    @abstractmethod
    def create_order(self, order_ref: str, amount: Decimal, currency: str, seller_account_ref: str | None, split_info: dict | None = None, metadata: dict | None = None) -> dict:
        pass

    @abstractmethod
    def get_payment_status(self, provider_order_id: str) -> dict:
        pass

    @abstractmethod
    def verify_callback(self, payload: dict) -> dict:
        pass

    @abstractmethod
    def verify_webhook(self, raw_body: bytes, signature: str, secret: str) -> bool:
        pass

    @abstractmethod
    def initiate_refund(self, provider_payment_id: str, amount: Decimal, reason: str, idempotency_key: str) -> dict:
        pass

    @abstractmethod
    def get_refund_status(self, provider_refund_id: str) -> dict:
        pass

    @abstractmethod
    def get_settlement_status(self, provider_settlement_id: str) -> dict:
        pass

    @abstractmethod
    def create_seller_account(self, user_id: str, seller_data: dict) -> dict:
        pass


def compute_hmac_sha256(raw_body: bytes, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()


def verify_hmac_sha256(raw_body: bytes, signature: str, secret: str) -> bool:
    if not signature or not secret:
        return False
    expected = compute_hmac_sha256(raw_body, secret)
    return hmac.compare_digest(expected, signature)


def make_ref(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:14].upper()}"
