import uuid
from datetime import datetime, timezone
from decimal import Decimal
from flask import Blueprint, g, request
from app.extensions import db
from app.models import (
    CollectionDetail,
    Complaint,
    Delivery,
    DeliveryStatusHistory,
    Listing,
    Order,
    OrderItem,
    OrderStatusHistory,
    Payment,
    Refund,
    Settlement,
)
from app.services.domain import (
    generate_order_number,
    get_cancellation_fee,
    get_commission_rate,
    process_refund_approval,
    release_inventory_for_order,
    reserve_inventory_atomic,
)
from app.utils.audit import log_audit
from app.utils.auth import auth_required
from app.utils.money import calculate_commission_split, fmt_money, to_decimal
from app.utils.notifications import create_notification
from app.utils.responses import APIError, success_response
from app.utils.security import sanitize_text
from app.utils.state_machine import validate_transition

orders_bp = Blueprint("orders", __name__, url_prefix="/api/v1/orders")


def _utcnow():
    return datetime.now(timezone.utc)


def _check_order_access(order: Order):
    user = g.current_user
    if user.id not in (order.buyer_id, order.seller_id) and not (user.has_role("admin") or user.has_role("super_admin")):
        raise APIError("You do not have permission to view this order.", 403, "FORBIDDEN")


@orders_bp.post("")
@auth_required
def create_direct_order():
    """Create a direct order for an eligible listing (with atomic reservation & 10% commission)."""
    data = request.get_json(silent=True) or {}
    listing_id = data.get("listing_id")
    lst = Listing.query.filter_by(id=listing_id).filter(Listing.deleted_at.is_(None)).first()
    if not lst or lst.status != "active":
        raise APIError("This listing is no longer available.", 409, "LISTING_UNAVAILABLE")
    if lst.seller_id == g.current_user.id:
        raise APIError("You cannot buy your own listing.", 400, "SELF_PURCHASE_NOT_ALLOWED")

    qty = max(1, int(data.get("quantity", 1)))
    if not (lst.category and lst.category.allow_multi_quantity):
        qty = 1

    fulfillment = data.get("fulfillment_type", "collection")
    if fulfillment not in ("collection", "delivery") or (fulfillment == "delivery" and not lst.delivery_available):
        fulfillment = "collection"
    delivery_fee = lst.delivery_fee_estimate if fulfillment == "delivery" else Decimal("0.00")

    eligible_amount = (to_decimal(lst.price) * qty).quantize(Decimal("0.01"))
    split = calculate_commission_split(eligible_amount, get_commission_rate(), delivery_fee)

    order = Order(
        order_number=generate_order_number(),
        buyer_id=g.current_user.id,
        seller_id=lst.seller_id,
        currency="INR",
        eligible_amount=split["eligible_amount"],
        delivery_fee=split["delivery_fee"],
        total_amount=split["buyer_total"],
        commission_rate=split["commission_rate"],
        commission_amount=split["commission_amount"],
        seller_allocation=split["seller_allocation"],
        status="awaiting_payment",
        payment_status="pending",
        fulfillment_type=fulfillment,
        settlement_status="not_eligible",
    )
    db.session.add(order)
    db.session.flush()

    db.session.add(OrderItem(
        order_id=order.id,
        listing_id=lst.id,
        listing_title_snapshot=lst.title,
        breed_snapshot=lst.breed,
        image_snapshot=lst.cover_image,
        quantity=qty,
        unit_price=lst.price,
        subtotal=eligible_amount,
    ))
    reserve_inventory_atomic(lst, qty, buyer_id=g.current_user.id, order_id=order.id, actor_id=g.current_user.id)

    if fulfillment == "delivery":
        d = Delivery(
            order_id=order.id, mode="seller_arranged", status="pending",
            delivery_address=sanitize_text(data.get("delivery_address"), 500), delivery_fee=delivery_fee,
        )
        db.session.add(d)
        db.session.flush()
        db.session.add(DeliveryStatusHistory(delivery_id=d.id, status="pending", note="Delivery created", actor_id=g.current_user.id))
    else:
        db.session.add(CollectionDetail(
            order_id=order.id,
            collection_location=lst.private_collection_address or f"{lst.city}, {lst.district}, {lst.state}",
            status="pending",
        ))

    db.session.add(OrderStatusHistory(order_id=order.id, from_status=None, to_status="awaiting_payment", actor_id=g.current_user.id, reason="Direct order created"))
    db.session.commit()
    return success_response(order.to_dict(include_details=True), message="Order created and inventory reserved.", status_code=201)


@orders_bp.get("/<order_id>")
@auth_required
def get_order(order_id: str):
    order = db.session.get(Order, order_id)
    if not order:
        raise APIError("Order not found.", 404, "NOT_FOUND")
    _check_order_access(order)
    return success_response(order.to_dict(include_details=True))


@orders_bp.get("/<order_id>/cancellation-preview")
@auth_required
def cancellation_preview(order_id: str):
    order = db.session.get(Order, order_id)
    if not order:
        raise APIError("Order not found.", 404, "NOT_FOUND")
    _check_order_access(order)
    cfg_fee = get_cancellation_fee()
    user_is_seller = g.current_user.id == order.seller_id
    # Fee does NOT apply to failed payments, unpaid orders, or seller-caused cancellations
    fee_applies = (
        not user_is_seller
        and order.payment_status == "successful"
        and order.status in ("paid", "confirmed", "ready_for_fulfillment")
    )
    return success_response({
        "order_id": order.id,
        "status": order.status,
        "payment_status": order.payment_status,
        "configured_cancellation_fee": fmt_money(cfg_fee),
        "fee_applies": fee_applies,
        "applicable_fee": fmt_money(cfg_fee if fee_applies else Decimal("0.00")),
        "estimated_refund": fmt_money(
            max(Decimal("0.00"), to_decimal(order.paid_amount) - (cfg_fee if fee_applies else Decimal("0.00")))
            if order.payment_status == "successful"
            else Decimal("0.00")
        ),
        "policy_note": "Configured ₹500 cancellation fee applies only to eligible buyer-initiated cancellations after payment verification. It never applies to failed payments or seller-caused cancellations.",
    })


@orders_bp.post("/<order_id>/cancel")
@auth_required
def cancel_order(order_id: str):
    order = db.session.get(Order, order_id)
    if not order:
        raise APIError("Order not found.", 404, "NOT_FOUND")
    _check_order_access(order)
    if order.status in ("cancelled", "refunded", "completed"):
        raise APIError("This order cannot be cancelled in its current status.", 409, "INVALID_STATE_TRANSITION")

    data = request.get_json(silent=True) or {}
    reason = sanitize_text(data.get("reason", "buyer_changed_mind"), 120)
    note = sanitize_text(data.get("note"), 1000)
    accept_fee = bool(data.get("accept_cancellation_fee", False))

    is_seller_cancel = g.current_user.id == order.seller_id
    is_admin_cancel = g.current_user.has_role("admin") or g.current_user.has_role("super_admin")

    # Unpaid / awaiting payment cancellation — immediate & zero fee
    if order.payment_status in ("pending", "failed", "cancelled"):
        old = order.status
        order.status = "cancelled"
        order.cancellation_reason = reason
        order.cancellation_note = note
        order.cancelled_by_id = g.current_user.id
        order.cancelled_at = _utcnow()
        order.cancellation_fee = Decimal("0.00")
        release_inventory_for_order(order, actor_id=g.current_user.id, reason=f"Order cancelled: {reason}")
        db.session.add(OrderStatusHistory(order_id=order.id, from_status=old, to_status="cancelled", actor_id=g.current_user.id, reason=f"Cancelled ({reason}). {note}"))
        other_user = order.buyer_id if is_seller_cancel else order.seller_id
        create_notification(other_user, "order_cancelled", "Order cancelled", f"Order {order.order_number} has been cancelled ({reason}).", link=f"/{'buyer' if is_seller_cancel else 'seller'}/orders/{order.id}")
        db.session.commit()
        return success_response(order.to_dict(include_details=True), message="Order cancelled and inventory released.")

    # Paid order cancellation — evaluate ₹500 fee policy & create refund request
    cfg_fee = get_cancellation_fee()
    fee_applies = (not is_seller_cancel) and (not is_admin_cancel) and reason not in ("seller_unavailable", "animal_unavailable", "incorrect_listing", "health_concern", "fraud_concern")
    if fee_applies and not accept_fee:
        raise APIError(
            f"A configurable cancellation fee of ₹{cfg_fee} applies. Please confirm fee acceptance before proceeding.",
            400,
            "FEE_CONFIRMATION_REQUIRED",
        )

    applied_fee = cfg_fee if fee_applies else Decimal("0.00")
    order.cancellation_fee = applied_fee
    order.cancellation_reason = reason
    order.cancellation_note = note
    order.cancelled_by_id = g.current_user.id
    old = order.status
    order.status = "refund_pending"

    payment = Payment.query.filter_by(order_id=order.id, status="successful").order_by(Payment.created_at.desc()).first()
    refund_obj = None
    if payment:
        refund_amt = max(Decimal("0.00"), to_decimal(payment.eligible_animal_amount) - applied_fee)
        refund_obj = Refund(
            order_id=order.id,
            payment_id=payment.id,
            requested_by_id=g.current_user.id,
            idempotency_key=f"CXLREF-{order.id}-{uuid.uuid4().hex[:8]}",
            refund_type="full" if applied_fee == Decimal("0.00") else "partial",
            currency="INR",
            amount=refund_amt,
            reason=f"Cancellation ({reason}): {note}",
            status="requested",
            is_mock=payment.is_mock,
        )
        db.session.add(refund_obj)
        db.session.flush()
        # If admin directly cancels, process refund immediately in dev/test
        if is_admin_cancel and refund_obj.amount > Decimal("0.00"):
            process_refund_approval(refund_obj, admin_id=g.current_user.id, admin_note="Processed on admin cancellation")

    db.session.add(OrderStatusHistory(order_id=order.id, from_status=old, to_status=order.status, actor_id=g.current_user.id, reason=f"Cancellation requested ({reason}). Fee: ₹{applied_fee}"))
    log_audit("order_cancellation_requested", "order", order.id, actor_id=g.current_user.id, reason=f"{reason} | fee={applied_fee}")
    create_notification(order.seller_id, "cancellation_requested", "Cancellation requested", f"Order {order.order_number} cancellation requested ({reason}).", link=f"/seller/orders/{order.id}")
    create_notification(order.buyer_id, "cancellation_requested", "Cancellation submitted", f"Cancellation for order {order.order_number} is pending refund review.", link=f"/buyer/orders/{order.id}")
    db.session.commit()
    return success_response({"order": order.to_dict(include_details=True), "refund": refund_obj.to_dict() if refund_obj else None}, message="Cancellation recorded and refund request queued.")


@orders_bp.post("/<order_id>/confirm-receipt")
@auth_required
def confirm_receipt(order_id: str):
    order = db.session.get(Order, order_id)
    if not order:
        raise APIError("Order not found.", 404, "NOT_FOUND")
    if order.buyer_id != g.current_user.id and not g.current_user.has_role("admin"):
        raise APIError("Only the buyer can confirm receipt.", 403, "FORBIDDEN")

    validate_transition("order", order.status, "completed")
    old = order.status
    order.status = "completed"
    order.completed_at = _utcnow()
    if order.collection:
        order.collection.status = "collection_completed"
        order.collection.buyer_confirmed_at = _utcnow()
    if order.delivery:
        order.delivery.status = "delivered"
        if not order.delivery.delivered_at:
            order.delivery.delivered_at = _utcnow()

    # Release mock settlement status to settled when completed (in mock mode only for demo flow)
    sett = Settlement.query.filter_by(order_id=order.id).first()
    if sett and sett.status in ("allocated", "pending") and sett.is_mock:
        sett.status = "processing"
        sett.notes = "Buyer confirmed receipt. Ready for admin settlement release."

    db.session.add(OrderStatusHistory(order_id=order.id, from_status=old, to_status="completed", actor_id=g.current_user.id, reason="Buyer confirmed receipt"))
    create_notification(
        order.seller_id, "order_completed", "Order completed!",
        f"Buyer confirmed receipt for order {order.order_number}. Thank you for trading on FarmConnect!",
        link=f"/seller/orders/{order.id}",
    )
    create_notification(
        order.buyer_id, "review_reminder", "Share your experience",
        f"Your order {order.order_number} is complete! Leave a review for the seller.",
        link=f"/buyer/reviews",
    )
    db.session.commit()
    return success_response(order.to_dict(include_details=True), message="Order marked completed! You can now leave a review.")


@orders_bp.post("/<order_id>/report-issue")
@auth_required
def report_order_issue(order_id: str):
    order = db.session.get(Order, order_id)
    if not order:
        raise APIError("Order not found.", 404, "NOT_FOUND")
    _check_order_access(order)
    data = request.get_json(silent=True) or {}
    desc = sanitize_text(data.get("description"), 2000)
    if len(desc) < 10:
        raise APIError("Please describe the issue (at least 10 characters).", 400, "VALIDATION_ERROR")

    ticket_num = f"CMP-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"
    comp = Complaint(
        ticket_number=ticket_num,
        user_id=g.current_user.id,
        order_id=order.id,
        against_user_id=order.seller_id if g.current_user.id == order.buyer_id else order.buyer_id,
        category=sanitize_text(data.get("category", "delivery"), 60),
        subject=sanitize_text(data.get("subject", f"Issue with Order {order.order_number}"), 180),
        description=desc,
        priority="high",
        status="open",
    )
    db.session.add(comp)
    db.session.commit()
    return success_response(comp.to_dict(), message=f"Issue reported as ticket {ticket_num}.", status_code=201)


@orders_bp.get("/<order_id>/history")
@auth_required
def order_history(order_id: str):
    order = db.session.get(Order, order_id)
    if not order:
        raise APIError("Order not found.", 404, "NOT_FOUND")
    _check_order_access(order)
    return success_response([h.to_dict() for h in order.status_history])
