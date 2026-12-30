from decimal import Decimal
import pytest
from app.utils.money import calculate_commission_split, calculate_proportional_refund
from app.utils.state_machine import validate_transition
from app.utils.responses import APIError


def test_commission_split_50k_exact():
    split = calculate_commission_split(Decimal("50000.00"))
    assert split["eligible_amount"] == Decimal("50000.00")
    assert split["commission_rate"] == Decimal("0.0000")
    assert split["commission_amount"] == Decimal("0.00")
    assert split["seller_allocation"] == Decimal("50000.00")
    assert split["buyer_total"] == Decimal("50000.00")


def test_commission_split_negotiated_57k():
    split = calculate_commission_split(Decimal("57000.00"))
    assert split["commission_amount"] == Decimal("0.00")
    assert split["seller_allocation"] == Decimal("57000.00")


def test_commission_excludes_delivery_fee():
    split = calculate_commission_split(Decimal("50000.00"), Decimal("0.10"), Decimal("2000.00"))
    assert split["commission_amount"] == Decimal("5000.00")
    assert split["seller_allocation"] == Decimal("45000.00")
    assert split["delivery_fee"] == Decimal("2000.00")
    assert split["buyer_total"] == Decimal("52000.00")


def test_commission_decimal_rounding():
    split = calculate_commission_split("333.33", Decimal("0.10"))
    assert split["commission_amount"] == Decimal("33.33")
    assert split["seller_allocation"] == Decimal("300.00")


def test_negative_amount_rejected():
    with pytest.raises(ValueError):
        calculate_commission_split("-100")


def test_proportional_full_refund():
    r = calculate_proportional_refund("50000.00", "50000.00", "5000.00", "45000.00")
    assert r["commission_reversal"] == Decimal("5000.00")
    assert r["seller_adjustment"] == Decimal("45000.00")


def test_proportional_partial_refund():
    r = calculate_proportional_refund("25000.00", "50000.00", "5000.00", "45000.00")
    assert r["commission_reversal"] == Decimal("2500.00")
    assert r["seller_adjustment"] == Decimal("22500.00")


def test_valid_and_invalid_state_transitions():
    validate_transition("listing", "draft", "submitted")
    validate_transition("listing", "submitted", "approved")
    validate_transition("order", "awaiting_payment", "paid")
    validate_transition("order", "paid", "confirmed")
    with pytest.raises(APIError):
        validate_transition("order", "cancelled", "paid")
    with pytest.raises(APIError):
        validate_transition("order", "refunded", "completed")
    with pytest.raises(APIError):
        validate_transition("inventory", "sold", "available")


def test_msg91_otp_provider_requires_credentials(app):
    from app.providers import MSG91OTPProvider
    with app.app_context():
        app.config["MSG91_AUTH_KEY"] = ""
        app.config["MSG91_TEMPLATE_ID"] = ""
        provider = MSG91OTPProvider()
        with pytest.raises(RuntimeError, match="MSG91 OTP is not configured"):
            provider.send_otp("9876543210", "123456")


def test_msg91_otp_provider_sends_without_mock(app, monkeypatch):
    import json
    from app.providers import MSG91OTPProvider

    captured = {}

    class FakeResp:
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return json.dumps({"type": "success", "request_id": "msg91-req-123"}).encode("utf-8")

    def fake_urlopen(req, timeout=15):
        captured["url"] = req.full_url
        captured["authkey"] = req.get_header("Authkey")
        return FakeResp()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    with app.app_context():
        app.config["MSG91_AUTH_KEY"] = "test-key"
        app.config["MSG91_TEMPLATE_ID"] = "test-tpl"
        provider = MSG91OTPProvider()
        res = provider.send_otp("9876543210", "654321")
        assert res["provider"] == "msg91"
        assert res["is_mock"] is False
        assert res["delivered"] is True
        assert res["reference"] == "msg91-req-123"
        assert "debug_code" not in res
        assert "mobile=919876543210" in captured["url"]
        assert "template_id=test-tpl" in captured["url"]
        assert captured["authkey"] == "test-key"


def test_smtp_email_provider_requires_credentials(app):
    from app.providers import SMTPEmailProvider
    with app.app_context():
        app.config["SMTP_HOST"] = ""
        app.config["SMTP_USERNAME"] = ""
        app.config["SMTP_PASSWORD"] = ""
        provider = SMTPEmailProvider()
        with pytest.raises(RuntimeError, match="SMTP email is not configured"):
            provider.send_email("user@example.com", "Test", "Body")


def test_smtp_email_provider_sends_real_message(app, monkeypatch):
    from app.providers import SMTPEmailProvider

    sent = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout=15):
            sent["host"] = host
            sent["port"] = port
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def ehlo(self):
            sent["ehlo"] = True
        def starttls(self, context=None):
            sent["starttls"] = True
        def login(self, user, pw):
            sent["user"] = user
            sent["pw"] = pw
        def send_message(self, msg):
            sent["to"] = msg["To"]
            sent["from"] = msg["From"]
            sent["subject"] = msg["Subject"]

    monkeypatch.setattr("smtplib.SMTP", FakeSMTP)
    with app.app_context():
        app.config["SMTP_HOST"] = "smtp.example.com"
        app.config["SMTP_PORT"] = 587
        app.config["SMTP_USERNAME"] = "sender@example.com"
        app.config["SMTP_PASSWORD"] = "app-pass"
        app.config["SMTP_USE_TLS"] = True
        app.config["SMTP_USE_SSL"] = False
        app.config["EMAIL_FROM"] = "no-reply@farmconnect.local"
        provider = SMTPEmailProvider()
        res = provider.send_email("buyer@example.com", "Login Code", "Your code is 123456")
        assert res["provider"] == "smtp"
        assert res["is_mock"] is False
        assert res["delivered"] is True
        assert sent["host"] == "smtp.example.com"
        assert sent["starttls"] is True
        assert sent["to"] == "buyer@example.com"
        assert sent["from"] == "sender@example.com"
