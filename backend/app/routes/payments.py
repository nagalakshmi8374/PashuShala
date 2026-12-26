import json
import uuid
from decimal import Decimal
from flask import Blueprint, current_app, g, request
from app.extensions import db
from app.models import Order, OrderStatusHistory, Payment, PaymentAttempt, PaymentEvent, Refund
from app.providers import get_payment_provider
from app.providers.base import compute_hmac_sha256
from app.services.domain import finalize_successful_payment
from app.utils.auth import auth_required
from app.utils.money import to_decimal
from app.utils.notifications import create_notification
from app.utils.responses import APIError, success_response
from app.utils.security import sanitize_text

payments_bp = Blueprint("payments", __name__, url_prefix="/api/v1/payments")


@payments_bp.post("/create-order")
@auth_required
def create_payment_order():
    """Create a server-side payment order using exact locked order price & 10% commission."""
    data = request.get_json(silent=True) or {}
    order_id = data.get("order_id")
    payment_type = data.get("payment_type", "full")
    if payment_type not in ("full", "advance", "balance"):
        payment_type = "full"

    order = db.session.get(Order, order_id)
    if not order:
        raise APIError("Order not found.", 404, "NOT_FOUND")
    if order.buyer_id != g.current_user.id and not g.current_user.has_role("admin"):
        raise APIError("You can only pay for your own orders.", 403, "FORBIDDEN")
    if order.payment_status == "successful":
        raise APIError("This order has already been paid.", 409, "ALREADY_PAID")
    if order.status in ("cancelled", "refunded"):
        raise APIError("Cannot initiate payment for a cancelled or refunded order.", 409, "INVALID_ORDER_STATUS")

    remaining = max(Decimal("0.00"), to_decimal(order.total_amount) - to_decimal(order.paid_amount))
    if remaining <= Decimal("0.00"):
        raise APIError("No remaining balance due on this order.", 409, "NO_BALANCE_DUE")

    if payment_type == "advance" and data.get("amount"):
        amt = to_decimal(data["amount"])
        if amt <= Decimal("0.00") or amt > remaining:
            raise APIError(f"Advance amount must be between ₹1 and ₹{remaining}.", 400, "INVALID_AMOUNT")
    else:
        amt = remaining
        payment_type = "balance" if to_decimal(order.paid_amount) > Decimal("0.00") else "full"

    eligible_part = min(amt, max(Decimal("0.00"), to_decimal(order.eligible_amount) - to_decimal(order.paid_amount)))
    delivery_part = max(Decimal("0.00"), amt - eligible_part)

    provider = get_payment_provider()
    prov_order = provider.create_order(
        order_ref=order.order_number,
        amount=amt,
        currency=order.currency,
        seller_account_ref=order.seller_id,
        split_info={
            "commission_rate": str(order.commission_rate),
            "commission_amount": str(order.commission_amount),
            "seller_allocation": str(order.seller_allocation),
        },
        metadata={"order_id": order.id, "buyer_id": order.buyer_id},
    )

    payment = Payment(
        order_id=order.id,
        buyer_id=order.buyer_id,
        seller_id=order.seller_id,
        payment_type=payment_type,
        provider=provider.name,
        is_mock=provider.is_mock,
        provider_order_id=prov_order["provider_order_id"],
        amount=amt,
        eligible_animal_amount=eligible_part,
        delivery_amount=delivery_part,
        fee_borne_by="platform",
        currency=order.currency,
        status="initiated",
        reconciliation_status="pending",
    )
    db.session.add(payment)
    db.session.flush()

    db.session.add(PaymentAttempt(
        payment_id=payment.id,
        provider_attempt_ref=prov_order["provider_order_id"],
        status="initiated",
        raw_response=prov_order,
    ))
    db.session.commit()

    # In dev/mock mode include webhook secret hint header name (never expose real production secret!)
    return success_response({
        "payment": payment.to_dict(),
        "checkout": prov_order,
        "order_summary": {
            "order_number": order.order_number,
            "eligible_animal_price": str(order.eligible_amount),
            "delivery_fee": str(order.delivery_fee),
            "buyer_total": str(order.total_amount),
            "commission_rate": "10%",
            "platform_commission": str(order.commission_amount),
            "seller_allocation": str(order.seller_allocation),
        },
    }, message="Payment order initiated.", status_code=201)


@payments_bp.post("/verify")
@auth_required
def verify_payment():
    """Verify payment outcome server-side through the configured provider."""
    data = request.get_json(silent=True) or {}
    payment_id = data.get("payment_id")
    provider_order_id = data.get("provider_order_id")

    payment = None
    if payment_id:
        payment = db.session.get(Payment, payment_id)
    elif provider_order_id:
        payment = Payment.query.filter_by(provider_order_id=provider_order_id).first()

    if not payment:
        raise APIError("Payment record not found.", 404, "NOT_FOUND")
    if payment.buyer_id != g.current_user.id and not g.current_user.has_role("admin"):
        raise APIError("Forbidden.", 403, "FORBIDDEN")

    # Idempotency: if already successful, return existing records without duplicating commission!
    if payment.status == "successful":
        order = db.session.get(Order, payment.order_id)
        return success_response({
            "payment": payment.to_dict(),
            "order": order.to_dict(include_details=True) if order else None,
            "duplicate_prevented": True,
        }, message="Payment already verified.")

    provider = get_payment_provider()
    # Guard: outcome parameter only allowed in mock mode
    if not provider.is_mock and "outcome" in data:
        raise APIError("Client-supplied payment outcomes are not permitted in live mode.", 403, "FORBIDDEN")

    verif = provider.verify_callback(data)
    status = verif["status"]

    db.session.add(PaymentAttempt(
        payment_id=payment.id,
        provider_attempt_ref=verif.get("provider_payment_id"),
        status=status,
        outcome=verif.get("outcome"),
        failure_reason=verif.get("failure_reason"),
        raw_response=verif,
    ))

    order = db.session.get(Order, payment.order_id)
    if status == "successful":
        payment, comm, sett = finalize_successful_payment(
            payment,
            provider_payment_id=verif.get("provider_payment_id"),
            method=verif.get("method", "mock_upi"),
            actor_id=g.current_user.id,
        )
        db.session.commit()
        return success_response({
            "payment": payment.to_dict(),
            "order": order.to_dict(include_details=True),
            "commission": comm.to_dict() if comm else None,
            "settlement": sett.to_dict() if sett else None,
        }, message="Payment verified! 10% commission and 90% seller allocation recorded.")

    # Failed / Cancelled / Timeout — NEVER recognize commission or mark sold!
    payment.status = status
    payment.failure_reason = verif.get("failure_reason")
    if order and order.payment_status != "successful":
        old = order.status
        order.payment_status = status
        order.status = "payment_failed" if status == "failed" else "awaiting_payment"
        db.session.add(OrderStatusHistory(
            order_id=order.id,
            from_status=old,
            to_status=order.status,
            actor_id=g.current_user.id,
            reason=f"Payment {status}: {payment.failure_reason}",
        ))
        create_notification(
            order.buyer_id,
            "payment_failed",
            "Payment could not be confirmed",
            f"Payment for order {order.order_number} did not succeed ({payment.failure_reason}). Please check your order status before retrying.",
            link=f"/buyer/orders/{order.id}",
        )
    db.session.commit()
    return success_response({
        "payment": payment.to_dict(),
        "order": order.to_dict(include_details=True) if order else None,
    }, message="Payment could not be confirmed. No commission was charged.", status_code=200)


@payments_bp.post("/webhook")
def payment_webhook():
    """
    HMAC-verified idempotent webhook endpoint.
    Duplicate event_ids are safely acknowledged without creating duplicate commissions or settlements.
    """
    raw_body = request.get_data() or b""
    signature = request.headers.get("X-FarmConnect-Signature", "")
    secret = current_app.config.get("PAYMENT_WEBHOOK_SECRET", "")

    provider = get_payment_provider()
    sig_valid = provider.verify_webhook(raw_body, signature, secret)
    if not sig_valid:
        raise APIError("Invalid webhook signature.", 401, "INVALID_SIGNATURE")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception:
        raise APIError("Invalid JSON webhook body.", 400, "INVALID_PAYLOAD")

    event_id = sanitize_text(payload.get("event_id"), 140)
    event_type = sanitize_text(payload.get("event_type", "payment.succeeded"), 60)
    if not event_id:
        raise APIError("Webhook event_id is required.", 400, "MISSING_EVENT_ID")

    # Idempotency check
    existing = PaymentEvent.query.filter_by(event_id=event_id).first()
    if existing:
        return success_response(
            {"event_id": event_id, "duplicate": True, "processed": existing.processed},
            message="Duplicate webhook event ignored idempotently.",
        )

    provider_order_id = payload.get("provider_order_id")
    payment = Payment.query.filter_by(provider_order_id=provider_order_id).first()

    evt = PaymentEvent(
        provider=provider.name,
        event_id=event_id,
        event_type=event_type,
        payment_id=payment.id if payment else None,
        signature_valid=True,
        processed=False,
        payload=payload,
    )
    db.session.add(evt)

    if not payment:
        evt.processing_note = "Payment record not found"
        db.session.commit()
        return success_response({"event_id": event_id, "processed": False}, message="Event logged.")

    # Verify amount if supplied
    if "amount" in payload and to_decimal(payload["amount"]) != to_decimal(payment.amount):
        payment.reconciliation_status = "mismatch"
        evt.processing_note = "Amount mismatch flagged for reconciliation"
        db.session.commit()
        return success_response({"event_id": event_id, "mismatch": True}, message="Amount mismatch flagged.")

    if event_type in ("payment.succeeded", "PAYMENT_SUCCESS_WEBHOOK"):
        finalize_successful_payment(
            payment,
            provider_payment_id=payload.get("provider_payment_id"),
            method=payload.get("method", "webhook"),
        )
        evt.processed = True
        evt.processing_note = "Payment finalized idempotently"
    elif event_type in ("payment.failed", "PAYMENT_FAILED_WEBHOOK"):
        if payment.status != "successful":
            payment.status = "failed"
            payment.failure_reason = sanitize_text(payload.get("reason", "Webhook reported failure"), 300)
        evt.processed = True
        evt.processing_note = "Failure recorded"

    db.session.commit()
    return success_response({"event_id": event_id, "processed": evt.processed, "duplicate": False}, message="Webhook processed.")


@payments_bp.get("/<payment_id>")
@auth_required
def get_payment(payment_id: str):
    payment = db.session.get(Payment, payment_id)
    if not payment:
        raise APIError("Payment not found.", 404, "NOT_FOUND")
    user = g.current_user
    if user.id not in (payment.buyer_id, payment.seller_id) and not (user.has_role("admin") or user.has_role("super_admin")):
        raise APIError("Forbidden.", 403, "FORBIDDEN")
    return success_response(payment.to_dict())


@payments_bp.post("/<payment_id>/refund-request")
@auth_required
def request_refund(payment_id: str):
    payment = db.session.get(Payment, payment_id)
    if not payment:
        raise APIError("Payment not found.", 404, "NOT_FOUND")
    user = g.current_user
    if user.id not in (payment.buyer_id, payment.seller_id) and not user.has_role("admin"):
        raise APIError("Forbidden.", 403, "FORBIDDEN")
    if payment.status not in ("successful", "partially_refunded"):
        raise APIError("Only successful payments are eligible for a refund request.", 409, "INVALID_PAYMENT_STATUS")

    data = request.get_json(silent=True) or {}
    reason = sanitize_text(data.get("reason"), 1000)
    if len(reason) < 5:
        raise APIError("Please provide a reason for the refund request.", 400, "VALIDATION_ERROR")

    amount = to_decimal(data.get("amount", payment.eligible_animal_amount))
    if amount <= Decimal("0.00") or amount > to_decimal(payment.amount):
        raise APIError("Refund amount must be positive and cannot exceed the paid amount.", 400, "INVALID_AMOUNT")

    existing_open = Refund.query.filter(
        Refund.payment_id == payment.id,
        Refund.status.in_(["requested", "under_review", "approved", "processing"]),
    ).first()
    if existing_open:
        raise APIError("A refund request is already active for this payment.", 409, "DUPLICATE_REFUND_REQUEST")

    idem_key = sanitize_text(data.get("idempotency_key"), 120) or f"REF-{payment.id}-{uuid.uuid4().hex[:8]}"
    refund = Refund(
        order_id=payment.order_id,
        payment_id=payment.id,
        requested_by_id=user.id,
        idempotency_key=idem_key,
        refund_type="full" if amount >= to_decimal(payment.eligible_animal_amount) else "partial",
        currency=payment.currency,
        amount=amount,
        reason=reason,
        status="requested",
        is_mock=payment.is_mock,
    )
    db.session.add(refund)
    db.session.commit()
    return success_response(refund.to_dict(), message="Refund request submitted for admin review.", status_code=201)
