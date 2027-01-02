import json
import logging
import smtplib
import ssl
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal
from email.message import EmailMessage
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
    """Testing-only OTP provider. Never use in development/production."""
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


class MSG91OTPProvider(BaseOTPProvider):
    """Live MSG91 SMS OTP provider for sending OTPs to registered Indian mobile numbers."""
    name = "msg91"

    def send_otp(self, mobile: str, code: str, purpose: str = "login") -> dict:
        auth_key = (current_app.config.get("MSG91_AUTH_KEY") or "").strip()
        template_id = (current_app.config.get("MSG91_TEMPLATE_ID") or "").strip()
        sender_id = (current_app.config.get("MSG91_SENDER_ID") or "").strip()
        base_url = (current_app.config.get("MSG91_OTP_URL") or "https://control.msg91.com/api/v5/otp").strip()

        if not auth_key or not template_id:
            raise RuntimeError(
                "MSG91 OTP is not configured. Set MSG91_AUTH_KEY and MSG91_TEMPLATE_ID in backend/.env."
            )

        digits = "".join(ch for ch in str(mobile) if ch.isdigit())
        if len(digits) == 10:
            intl_mobile = f"91{digits}"
        elif len(digits) == 12 and digits.startswith("91"):
            intl_mobile = digits
        else:
            raise RuntimeError("Invalid Indian mobile number format for SMS OTP.")

        params = {
            "template_id": template_id,
            "mobile": intl_mobile,
            "otp": code,
        }
        if sender_id:
            params["sender"] = sender_id
        url = f"{base_url}?{urllib.parse.urlencode(params)}"

        req = urllib.request.Request(
            url,
            data=json.dumps({"OTP": code}).encode("utf-8"),
            headers={
                "authkey": auth_key,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                data = json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            logger.error("MSG91 OTP HTTP error %s for mobile ending %s: %s", exc.code, digits[-4:], body[:200])
            raise RuntimeError("Failed to send OTP via MSG91 SMS gateway.") from exc
        except Exception as exc:
            logger.error("MSG91 OTP request failed for mobile ending %s: %s", digits[-4:], exc)
            raise RuntimeError("Unable to reach MSG91 SMS gateway.") from exc

        if str(data.get("type", "")).lower() != "success":
            logger.error("MSG91 OTP rejected for mobile ending %s: %s", digits[-4:], str(data)[:200])
            raise RuntimeError(data.get("message") or "MSG91 rejected the OTP delivery request.")

        logger.info("[MSG91 OTP] Sent OTP to mobile ending %s purpose=%s ref=%s", digits[-4:], purpose, data.get("request_id"))
        return {
            "provider": self.name,
            "is_mock": False,
            "delivered": True,
            "reference": data.get("request_id") or make_ref("MSG91"),
        }


class MockEmailProvider(BaseEmailProvider):
    name = "mock"

    def send_email(self, to_email: str, subject: str, body: str) -> dict:
        logger.info("[MOCK EMAIL] to=%s subject=%s", to_email, subject)
        return {"provider": self.name, "is_mock": True, "delivered": True, "reference": make_ref("MOCKMAIL")}


class SMTPEmailProvider(BaseEmailProvider):
    """Live SMTP email provider for sending email verification codes and notifications."""
    name = "smtp"

    def send_email(self, to_email: str, subject: str, body: str) -> dict:
        host = (current_app.config.get("SMTP_HOST") or "").strip()
        port = int(current_app.config.get("SMTP_PORT") or 587)
        username = (current_app.config.get("SMTP_USERNAME") or "").strip()
        password = current_app.config.get("SMTP_PASSWORD") or ""
        use_tls = bool(current_app.config.get("SMTP_USE_TLS", True))
        use_ssl = bool(current_app.config.get("SMTP_USE_SSL", False))
        from_addr = (current_app.config.get("EMAIL_FROM") or username).strip()

        if not host or not username or not password:
            raise RuntimeError(
                "SMTP email is not configured. Set SMTP_HOST, SMTP_USERNAME, and SMTP_PASSWORD in backend/.env."
            )
        if not from_addr or from_addr.endswith(".local"):
            from_addr = username

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = from_addr
        msg["To"] = to_email
        msg.set_content(body)

        try:
            if use_ssl or port == 465:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(host, port, timeout=15, context=context) as server:
                    server.login(username, password)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(host, port, timeout=15) as server:
                    server.ehlo()
                    if use_tls:
                        context = ssl.create_default_context()
                        server.starttls(context=context)
                        server.ehlo()
                    server.login(username, password)
                    server.send_message(msg)
        except smtplib.SMTPAuthenticationError as exc:
            logger.error("SMTP authentication failed for host=%s user=%s", host, username)
            raise RuntimeError("SMTP authentication failed. Check SMTP_USERNAME and SMTP_PASSWORD (use an App Password for Gmail).") from exc
        except Exception as exc:
            logger.error("SMTP email delivery failed for host=%s: %s", host, exc)
            raise RuntimeError("Failed to send verification email via SMTP server.") from exc

        logger.info("[SMTP EMAIL] Sent email subject='%s' to %s", subject, to_email)
        return {"provider": self.name, "is_mock": False, "delivered": True, "reference": make_ref("SMTPMAIL")}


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
    name = current_app.config.get("OTP_PROVIDER", "msg91").lower()
    if name == "msg91":
        return MSG91OTPProvider()
    if name == "mock":
        if current_app.config.get("APP_ENV") == "production":
            raise RuntimeError("Mock OTP provider is strictly forbidden in production.")
        return MockOTPProvider()
    raise RuntimeError(f"OTP provider '{name}' is not supported. Use 'msg91'.")


def get_email_provider() -> BaseEmailProvider:
    name = current_app.config.get("EMAIL_PROVIDER", "smtp").lower()
    if name == "smtp":
        return SMTPEmailProvider()
    if name == "mock":
        if current_app.config.get("APP_ENV") == "production":
            raise RuntimeError("Mock email provider is strictly forbidden in production.")
        return MockEmailProvider()
    raise RuntimeError(f"Email provider '{name}' is not supported. Use 'smtp'.")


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
