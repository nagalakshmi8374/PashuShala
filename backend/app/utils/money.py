from decimal import Decimal, ROUND_HALF_UP

TWO_PLACES = Decimal("0.01")
FOUR_PLACES = Decimal("0.0001")
DEFAULT_COMMISSION_RATE = Decimal("0.1000")
DEFAULT_CURRENCY = "INR"


def to_decimal(value) -> Decimal:
    if value is None:
        return Decimal("0.00")
    if isinstance(value, Decimal):
        return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def to_rate(value) -> Decimal:
    if value is None:
        return DEFAULT_COMMISSION_RATE
    return Decimal(str(value)).quantize(FOUR_PLACES, rounding=ROUND_HALF_UP)


def calculate_commission_split(
    eligible_amount,
    commission_rate=DEFAULT_COMMISSION_RATE,
    delivery_fee=Decimal("0.00"),
) -> dict[str, Decimal]:
    """
    Calculate FarmConnect commission and seller allocation using exact decimal math.
    Commission applies strictly to the eligible animal selling price, NOT delivery charges.
    """
    animal_price = to_decimal(eligible_amount)
    rate = to_rate(commission_rate)
    delivery = to_decimal(delivery_fee)

    if animal_price < Decimal("0.00"):
        raise ValueError("Eligible animal price cannot be negative.")
    if rate < Decimal("0.0000") or rate > Decimal("1.0000"):
        raise ValueError("Commission rate must be between 0 and 1.")
    if delivery < Decimal("0.00"):
        raise ValueError("Delivery fee cannot be negative.")

    commission_amount = (animal_price * rate).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    seller_allocation = (animal_price - commission_amount).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    buyer_total = (animal_price + delivery).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)

    return {
        "eligible_amount": animal_price,
        "commission_rate": rate,
        "commission_amount": commission_amount,
        "seller_allocation": seller_allocation,
        "delivery_fee": delivery,
        "buyer_total": buyer_total,
    }


def calculate_proportional_refund(
    refund_amount,
    original_eligible_amount,
    original_commission_amount,
    original_seller_allocation,
) -> dict[str, Decimal]:
    """Compute proportional commission reversal and seller adjustment for full or partial refunds."""
    refund = to_decimal(refund_amount)
    orig_total = to_decimal(original_eligible_amount)
    orig_comm = to_decimal(original_commission_amount)
    orig_seller = to_decimal(original_seller_allocation)

    if refund <= Decimal("0.00") or refund > orig_total:
        raise ValueError("Refund amount must be positive and cannot exceed original eligible amount.")

    if refund == orig_total:
        return {
            "refund_amount": refund,
            "commission_reversal": orig_comm,
            "seller_adjustment": orig_seller,
        }

    ratio = refund / orig_total
    comm_reversal = (orig_comm * ratio).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    seller_adj = (refund - comm_reversal).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    return {
        "refund_amount": refund,
        "commission_reversal": comm_reversal,
        "seller_adjustment": seller_adj,
    }


def fmt_money(value) -> str:
    return str(to_decimal(value))
