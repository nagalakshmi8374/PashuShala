import logging
from decimal import Decimal
from flask import current_app
from app.providers.base import (
    BaseOTPProvider,
    BaseEmailProvider,
    BaseSMSProvider,
    BaseStorageProvider,
    BasePaymentProvider,
    compute_hmac_sha256,
    verify_hmac_sha256,
    make_ref,
)
from app.utils.money import to_decimal, fmt_money

logger = logging.getLogger(__name__)


class MockOTPProvider(BaseOTPProvider):
    """Development-only OTP provider. Never use in production."""
    name = "mock"

    def send_otp(self, mobile: str, code: str, purpose: str = "login") -> dict:
        logger.info("[MOCK OTP] mobile=%s purpose=%s code=%s", mobile, purpose, code)
        return {
            "provider": self.name,
            "is_mock": True,
            "delivered": True,
            "reference": make_ref("MOCKOTP"),
            "debug_code": code if current_app.config.get("APP_ENV") != "production" else None,
        }


class MockEmailProvider(BaseEmailProvider):
    name = "mock"

    def send_email(self, to_email: str, subject: str, body: str) -> dict:
        logger.info("[MOCK EMAIL] to=%s subject=%s", to_email, subject)
        return {"provider": self.name, "is_mock": True, "delivered": True, "reference": make_ref("MOCKMAIL")}


class MockSMSProvider(BaseSMSProvider):
    name = "mock"

    def send_sms(self, mobile: str, message: str) -> dict:
        logger.info("[MOCK SMS] to=%s msg=%s", mobile, message[:120])
        return {"provider": self.name, "is_mock": True, "delivered": True, "reference": make_ref("MOCKSMS")}


class LocalStorageProvider(BaseStorageProvider):
    name = "local"

    def get_public_url(self, storage_key: str) -> str:
        return f"/api/v1/uploads/{storage_key}"


class MockPaymentProvider(BasePaymentProvider):
    """
    Development/Test payment gateway simulating Cashfree Easy Split style marketplace flows:
    - Order creation
    - Payment verification (success / failed / cancelled / timeout)
    - HMAC-signed webhooks
    - Refunds (success / failure)
    - Seller split settlements (settled / failed / processing)
    """
    name = "mock"
    is_mock = True

    def create_order(
        self,
        order_ref: str,
        amount: Decimal,
        currency: str = "INR",
        seller_account_ref: str | None = None,
        split_info: dict | None = None,
        metadata: dict | None = None,
    ) -> dict:
        provider_order_id = make_ref("MOCKORD")
        amt = to_decimal(amount)
        return {
            "provider": self.name,
            "is_mock": True,
            "mode_label": "DEVELOPMENT / TEST PAYMENT MODE",
            "provider_order_id": provider_order_id,
            "payment_session_id": make_ref("MOCKSESS"),
            "order_ref": order_ref,
            "amount": fmt_money(amt),
            "currency": currency,
            "status": "initiated",
            "seller_account_ref": seller_account_ref,
            "split_info": split_info or {},
            "checkout_options": ["success", "failure", "cancelled", "timeout"],
        }

    def get_payment_status(self, provider_order_id: str) -> dict:
        return {
            "provider": self.name,
            "is_mock": True,
            "provider_order_id": provider_order_id,
            "status": "checked",
        }

    def verify_callback(self, payload: dict) -> dict:
        outcome = str(payload.get("outcome", "success")).lower()
        provider_payment_id = payload.get("provider_payment_id") or make_ref("MOCKPAY")
        status_map = {
            "success": "successful",
            "successful": "successful",
            "failure": "failed",
            "failed": "failed",
            "cancel": "cancelled",
            "cancelled": "cancelled",
            "timeout": "failed",
        }
        status = status_map.get(outcome, "failed")
        return {
            "provider": self.name,
            "is_mock": True,
            "provider_payment_id": provider_payment_id,
            "status": status,
            "outcome": outcome,
            "method": payload.get("method", "mock_upi"),
            "failure_reason": None if status == "successful" else f"Simulated mock {outcome}",
        }

    def verify_webhook(self, raw_body: bytes, signature: str, secret: str) -> bool:
        return verify_hmac_sha256(raw_body, signature, secret)

    def sign_webhook(self, raw_body: bytes, secret: str) -> str:
        return compute_hmac_sha256(raw_body, secret)

    def initiate_refund(self, provider_payment_id: str, amount: Decimal, reason: str, idempotency_key: str) -> dict:
        simulate_fail = "fail" in (reason or "").lower() and "simulate_fail" in (reason or "").lower()
        return {
            "provider": self.name,
            "is_mock": True,
            "provider_refund_id": make_ref("MOCKREF"),
            "provider_payment_id": provider_payment_id,
            "amount": fmt_money(amount),
            "status": "failed" if simulate_fail else "completed",
            "idempotency_key": idempotency_key,
            "message": "Simulated refund failure" if simulate_fail else "Simulated mock refund completed",
        }

    def get_refund_status(self, provider_refund_id: str) -> dict:
        return {
            "provider": self.name,
            "is_mock": True,
            "provider_refund_id": provider_refund_id,
            "status": "completed",
        }

    def get_settlement_status(self, provider_settlement_id: str) -> dict:
        return {
            "provider": self.name,
            "is_mock": True,
            "provider_settlement_id": provider_settlement_id,
            "status": "settled",
        }

    def create_seller_account(self, user_id: str, seller_data: dict) -> dict:
        return {
            "provider": self.name,
            "is_mock": True,
            "provider_account_id": make_ref("MOCKVEND"),
            "onboarding_status": "verified_mock",
            "note": "Development mock vendor account. Real KYC/bank onboarding required for Cashfree Easy Split or Razorpay Route.",
        }


class CashfreeEasySplitAdapter(BasePaymentProvider):
    """
    Placeholder adapter structure for Cashfree Easy Split marketplace payments.
    Activate ONLY after official merchant approval, livestock category approval,
    vendor onboarding API credentials, and webhook secrets are supplied.
    """
    name = "cashfree_easy_split"
    is_mock = False

    def _not_configured(self, op: str):
        raise RuntimeError(
            f"Cashfree Easy Split ({op}) requires approved production/sandbox credentials "
            "(PAYMENT_CLIENT_ID, PAYMENT_CLIENT_SECRET, PAYMENT_WEBHOOK_SECRET) and live API integration."
        )

    def create_order(self, order_ref, amount, currency, seller_account_ref, split_info=None, metadata=None):
        self._not_configured("create_order")

    def get_payment_status(self, provider_order_id):
        self._not_configured("get_payment_status")

    def verify_callback(self, payload):
        self._not_configured("verify_callback")

    def verify_webhook(self, raw_body, signature, secret):
        return False

    def initiate_refund(self, provider_payment_id, amount, reason, idempotency_key):
        self._not_configured("initiate_refund")

    def get_refund_status(self, provider_refund_id):
        self._not_configured("get_refund_status")

    def get_settlement_status(self, provider_settlement_id):
        self._not_configured("get_settlement_status")

    def create_seller_account(self, user_id, seller_data):
        self._not_configured("create_seller_account")


class RazorpayRouteAdapter(BasePaymentProvider):
    """Placeholder adapter structure for Razorpay Route (subject to eligibility & approval)."""
    name = "razorpay_route"
    is_mock = False

    def _not_configured(self, op: str):
        raise RuntimeError(
            f"Razorpay Route ({op}) requires approved marketplace credentials and Route enablement."
        )

    def create_order(self, order_ref, amount, currency, seller_account_ref, split_info=None, metadata=None):
        self._not_configured("create_order")

    def get_payment_status(self, provider_order_id):
        self._not_configured("get_payment_status")

    def verify_callback(self, payload):
        self._not_configured("verify_callback")

    def verify_webhook(self, raw_body, signature, secret):
        return False

    def initiate_refund(self, provider_payment_id, amount, reason, idempotency_key):
        self._not_configured("initiate_refund")

    def get_refund_status(self, provider_refund_id):
        self._not_configured("get_refund_status")

    def get_settlement_status(self, provider_settlement_id):
        self._not_configured("get_settlement_status")

    def create_seller_account(self, user_id, seller_data):
        self._not_configured("create_seller_account")


def get_otp_provider() -> BaseOTPProvider:
    name = current_app.config.get("OTP_PROVIDER", "mock").lower()
    if name == "mock":
        return MockOTPProvider()
    raise RuntimeError(f"OTP provider '{name}' is not configured with live credentials.")


def get_email_provider() -> BaseEmailProvider:
    name = current_app.config.get("EMAIL_PROVIDER", "mock").lower()
    if name == "mock":
        return MockEmailProvider()
    raise RuntimeError(f"Email provider '{name}' is not configured with live credentials.")


def get_sms_provider() -> BaseSMSProvider:
    name = current_app.config.get("SMS_PROVIDER", "mock").lower()
    if name == "mock":
        return MockSMSProvider()
    raise RuntimeError(f"SMS provider '{name}' is not configured with live credentials.")


def get_storage_provider() -> BaseStorageProvider:
    return LocalStorageProvider()


def get_payment_provider() -> BasePaymentProvider:
    name = current_app.config.get("PAYMENT_PROVIDER", "mock").lower()
    if name == "mock":
        if current_app.config.get("APP_ENV") == "production":
            raise RuntimeError("Mock payment provider is strictly forbidden in production.")
        return MockPaymentProvider()
    if name == "cashfree_easy_split":
        return CashfreeEasySplitAdapter()
    if name == "razorpay_route":
        return RazorpayRouteAdapter()
    raise RuntimeError(f"Unsupported payment provider: {name}")
