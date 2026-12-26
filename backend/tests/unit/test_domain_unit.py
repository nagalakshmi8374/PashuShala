from decimal import Decimal
import pytest
from app.utils.money import calculate_commission_split, calculate_proportional_refund
from app.utils.state_machine import validate_transition
from app.utils.responses import APIError


def test_commission_split_50k_exact():
    split = calculate_commission_split(Decimal("50000.00"))
    assert split["eligible_amount"] == Decimal("50000.00")
    assert split["commission_rate"] == Decimal("0.1000")
    assert split["commission_amount"] == Decimal("5000.00")
    assert split["seller_allocation"] == Decimal("45000.00")
    assert split["buyer_total"] == Decimal("50000.00")


def test_commission_split_negotiated_57k():
    split = calculate_commission_split(Decimal("57000.00"))
    assert split["commission_amount"] == Decimal("5700.00")
    assert split["seller_allocation"] == Decimal("51300.00")


def test_commission_excludes_delivery_fee():
    split = calculate_commission_split(Decimal("50000.00"), Decimal("0.10"), Decimal("2000.00"))
    assert split["commission_amount"] == Decimal("5000.00")
    assert split["seller_allocation"] == Decimal("45000.00")
    assert split["delivery_fee"] == Decimal("2000.00")
    assert split["buyer_total"] == Decimal("52000.00")


def test_commission_decimal_rounding():
    split = calculate_commission_split("333.33")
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
