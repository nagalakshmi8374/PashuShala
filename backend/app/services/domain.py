"""Core domain service layer shared across routes for atomic, validated business operations."""

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from flask import current_app
from app.extensions import db
from app.models import (
    Advertisement,
    CollectionDetail,
    Commission,
    Delivery,
    DeliveryStatusHistory,
    Inventory,
    InventoryTransaction,
    Listing,
    ListingStatusHistory,
    Order,
    OrderItem,
    OrderStatusHistory,
    Payment,
    PlatformSetting,
    PurchaseRequest,
    PurchaseRequestHistory,
    Refund,
    Reservation,
    Settlement,
)
from app.providers import get_payment_provider
from app.utils.audit import log_audit
from app.utils.money import DEFAULT_COMMISSION_RATE, calculate_commission_split, calculate_proportional_refund, to_decimal, to_rate
from app.utils.notifications import create_notification
from app.utils.responses import APIError
from app.utils.state_machine import validate_transition


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def get_setting(key: str, default: str = "") -> str:
    setting = PlatformSetting.query.filter_by(key=key).first()
    return setting.value if setting else default


def get_commission_rate() -> Decimal:
    raw = get_setting("commission_rate", current_app.config.get("DEFAULT_COMMISSION_RATE", "0.10"))
    return to_rate(raw)


def get_cancellation_fee() -> Decimal:
    raw = get_setting("cancellation_fee_inr", current_app.config.get("DEFAULT_CANCELLATION_FEE_INR", "500.00"))
    return to_decimal(raw)


def expire_outdated_advertisements() -> int:
    """Deactivate advertisements whose end date has passed or whose listing is sold/removed."""
    now = utcnow()
    count = 0
    active_ads = Advertisement.query.filter(Advertisement.status.in_(["active", "scheduled", "approved"])).all()
    for ad in active_ads:
        ends = ad.ends_at
        if ends and ends.tzinfo is None:
            ends = ends.replace(tzinfo=timezone.utc)
        starts = ad.starts_at
        if starts and starts.tzinfo is None:
            starts = starts.replace(tzinfo=timezone.utc)

        if ends and ends <= now:
            ad.status = "expired"
            create_notification(
                ad.seller_id,
                "advertisement_expired",
                "Advertisement expired",
                f"Your featured advertisement for '{ad.listing.title if ad.listing else 'listing'}' has expired.",
                link="/seller/advertisements",
            )
            count += 1
        elif ad.listing and ad.listing.status in ("sold", "removed", "expired", "rejected"):
            ad.status = "expired"
            count += 1
        elif ad.status == "scheduled" and starts and starts <= now and (not ends or ends > now):
            ad.status = "active"
    if count:
        db.session.flush()
    return count


def get_active_ad_map() -> dict[str, Advertisement]:
    """Return mapping listing_id -> highest priority active Advertisement."""
    expire_outdated_advertisements()
    now = utcnow()
    ads = (
        Advertisement.query.filter(Advertisement.status == "active")
        .order_by(Advertisement.priority.desc(), Advertisement.created_at.desc())
        .all()
    )
    ad_map: dict[str, Advertisement] = {}
    for ad in ads:
        ends = ad.ends_at
        if ends and ends.tzinfo is None:
            ends = ends.replace(tzinfo=timezone.utc)
        if ends and ends <= now:
            continue
        if ad.listing_id not in ad_map:
            ad_map[ad.listing_id] = ad
    return ad_map


def ensure_inventory(listing: Listing) -> Inventory:
    inv = Inventory.query.filter_by(listing_id=listing.id).first()
    if not inv:
        inv = Inventory(
            listing_id=listing.id,
            seller_id=listing.seller_id,
            total_quantity=listing.quantity,
            available_quantity=listing.quantity,
            reserved_quantity=0,
            sold_quantity=0,
            unavailable_quantity=0,
            status="available",
        )
        db.session.add(inv)
        db.session.flush()
        db.session.add(InventoryTransaction(
            inventory_id=inv.id,
            actor_id=listing.seller_id,
            transaction_type="initial",
            quantity_delta=listing.quantity,
            reference_type="listing",
            reference_id=listing.id,
            notes="Initial inventory created with listing",
        ))
    return inv


def reserve_inventory_atomic(listing: Listing, quantity: int, buyer_id: str, order_id: str | None = None, pr_id: str | None = None, actor_id: str | None = None) -> Reservation:
    """Transaction-safe reservation using SELECT ... FOR UPDATE (where supported by DB engine)."""
    inv = (
        Inventory.query.filter_by(listing_id=listing.id)
        .with_for_update()
        .first()
    )
    if not inv:
        inv = ensure_inventory(listing)

    if listing.status not in ("active", "reserved"):
        raise APIError("This listing is no longer available for purchase.", 409, "LISTING_UNAVAILABLE")

    if inv.available_quantity < quantity:
        raise APIError(
            "Insufficient available inventory. This animal may already be reserved or sold.",
            409,
            "INVENTORY_UNAVAILABLE",
        )

    inv.available_quantity -= quantity
    inv.reserved_quantity += quantity
    if inv.available_quantity == 0:
        inv.status = "reserved"
        if listing.status == "active":
            old_status = listing.status
            listing.status = "reserved"
            db.session.add(ListingStatusHistory(
                listing_id=listing.id,
                from_status=old_status,
                to_status="reserved",
                actor_id=actor_id or buyer_id,
                reason="Inventory reserved for accepted order",
            ))

    reservation = Reservation(
        inventory_id=inv.id,
        listing_id=listing.id,
        buyer_id=buyer_id,
        order_id=order_id,
        purchase_request_id=pr_id,
        quantity=quantity,
        status="active",
        expires_at=utcnow() + timedelta(hours=24),
    )
    db.session.add(reservation)
    db.session.add(InventoryTransaction(
        inventory_id=inv.id,
        actor_id=actor_id or buyer_id,
        transaction_type="reserve",
        quantity_delta=-quantity,
        reference_type="order" if order_id else "purchase_request",
        reference_id=order_id or pr_id,
        notes=f"Reserved {quantity} unit(s)",
    ))
    db.session.flush()
    return reservation


def release_inventory_for_order(order: Order, actor_id: str | None = None, reason: str = "Order cancelled") -> None:
    reservations = Reservation.query.filter_by(order_id=order.id, status="active").all()
    for res in reservations:
        inv = Inventory.query.filter_by(id=res.inventory_id).with_for_update().first()
        if not inv:
            continue
        inv.reserved_quantity = max(0, inv.reserved_quantity - res.quantity)
        inv.available_quantity += res.quantity
        inv.status = "available"
        res.status = "released"

        listing = db.session.get(Listing, res.listing_id)
        if listing and listing.status == "reserved":
            listing.status = "active"
            db.session.add(ListingStatusHistory(
                listing_id=listing.id,
                from_status="reserved",
                to_status="active",
                actor_id=actor_id,
                reason=reason,
            ))
        db.session.add(InventoryTransaction(
            inventory_id=inv.id,
            actor_id=actor_id,
            transaction_type="release",
            quantity_delta=res.quantity,
            reference_type="order",
            reference_id=order.id,
            notes=reason,
        ))


def mark_inventory_sold_for_order(order: Order, actor_id: str | None = None) -> None:
    reservations = Reservation.query.filter_by(order_id=order.id, status="active").all()
    if reservations:
        for res in reservations:
            inv = Inventory.query.filter_by(id=res.inventory_id).with_for_update().first()
            if not inv:
                continue
            inv.reserved_quantity = max(0, inv.reserved_quantity - res.quantity)
            inv.sold_quantity += res.quantity
            res.status = "converted_to_sold"
            if inv.available_quantity == 0 and inv.reserved_quantity == 0:
                inv.status = "sold"
                listing = db.session.get(Listing, res.listing_id)
                if listing and listing.status in ("active", "reserved"):
                    old = listing.status
                    listing.status = "sold"
                    db.session.add(ListingStatusHistory(
                        listing_id=listing.id,
                        from_status=old,
                        to_status="sold",
                        actor_id=actor_id,
                        reason=f"Sold via order {order.order_number}",
                    ))
                    # Automatically expire active ads for sold listings
                    for ad in Advertisement.query.filter_by(listing_id=listing.id, status="active").all():
                        ad.status = "expired"
            db.session.add(InventoryTransaction(
                inventory_id=inv.id,
                actor_id=actor_id,
                transaction_type="sell",
                quantity_delta=-res.quantity,
                reference_type="order",
                reference_id=order.id,
                notes=f"Marked sold for order {order.order_number}",
            ))
    else:
        for item in order.items:
            inv = Inventory.query.filter_by(listing_id=item.listing_id).with_for_update().first()
            if inv:
                inv.available_quantity = max(0, inv.available_quantity - item.quantity)
                inv.sold_quantity += item.quantity
                if inv.available_quantity == 0 and inv.reserved_quantity == 0:
                    inv.status = "sold"


def generate_order_number() -> str:
    return f"FC-{utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


def create_order_from_purchase_request(pr: PurchaseRequest, actor_id: str) -> Order:
    """Convert an accepted purchase request into an Order with atomic inventory lock and 10% commission snapshot."""
    if pr.order_id:
        existing = db.session.get(Order, pr.order_id)
        if existing:
            return existing

    listing = db.session.get(Listing, pr.listing_id)
    if not listing:
        raise APIError("Listing not found.", 404, "NOT_FOUND")

    agreed_unit = to_decimal(pr.agreed_unit_price or pr.requested_unit_price)
    eligible_amount = (agreed_unit * pr.quantity).quantize(Decimal("0.01"))
    delivery_fee = to_decimal(pr.delivery_fee if pr.fulfillment_type == "delivery" else Decimal("0.00"))
    rate = get_commission_rate()
    split = calculate_commission_split(eligible_amount, rate, delivery_fee)

    order = Order(
        order_number=generate_order_number(),
        purchase_request_id=pr.id,
        buyer_id=pr.buyer_id,
        seller_id=pr.seller_id,
        currency="INR",
        eligible_amount=split["eligible_amount"],
        delivery_fee=split["delivery_fee"],
        total_amount=split["buyer_total"],
        commission_rate=split["commission_rate"],
        commission_amount=split["commission_amount"],
        seller_allocation=split["seller_allocation"],
        status="awaiting_payment",
        payment_status="pending",
        fulfillment_type=pr.fulfillment_type,
        settlement_status="not_eligible",
    )
    db.session.add(order)
    db.session.flush()

    db.session.add(OrderItem(
        order_id=order.id,
        listing_id=listing.id,
        listing_title_snapshot=listing.title,
        breed_snapshot=listing.breed,
        image_snapshot=listing.cover_image,
        quantity=pr.quantity,
        unit_price=agreed_unit,
        subtotal=eligible_amount,
    ))

    # Reserve inventory atomically — prevents double-selling!
    reserve_inventory_atomic(
        listing=listing,
        quantity=pr.quantity,
        buyer_id=pr.buyer_id,
        order_id=order.id,
        pr_id=pr.id,
        actor_id=actor_id,
    )

    # Setup collection or delivery record
    if pr.fulfillment_type == "delivery":
        delivery = Delivery(
            order_id=order.id,
            mode="seller_arranged",
            status="pending",
            delivery_address=pr.delivery_address or "",
            delivery_fee=delivery_fee,
            scheduled_date=pr.requested_date,
        )
        db.session.add(delivery)
        db.session.flush()
        db.session.add(DeliveryStatusHistory(
            delivery_id=delivery.id,
            status="pending",
            note="Delivery record created with order",
            actor_id=actor_id,
        ))
    else:
        db.session.add(CollectionDetail(
            order_id=order.id,
            collection_location=listing.private_collection_address or f"{listing.city}, {listing.district}, {listing.state}",
            scheduled_date=pr.requested_date,
            status="pending",
        ))

    db.session.add(OrderStatusHistory(
        order_id=order.id,
        from_status=None,
        to_status="awaiting_payment",
        actor_id=actor_id,
        reason="Order created from accepted purchase request",
    ))

    old_pr_status = pr.status
    pr.status = "converted_to_order"
    pr.order_id = order.id
    pr.last_actor_id = actor_id
    db.session.add(PurchaseRequestHistory(
        purchase_request_id=pr.id,
        from_status=old_pr_status,
        to_status="converted_to_order",
        actor_id=actor_id,
        note=f"Converted to order {order.order_number}",
    ))

    create_notification(
        pr.buyer_id,
        "order_created",
        "Purchase request accepted — Order ready",
        f"Your request for '{listing.title}' was accepted. Order {order.order_number} awaits payment (₹{order.total_amount}).",
        link=f"/buyer/orders/{order.id}",
    )
    return order


def finalize_successful_payment(payment: Payment, provider_payment_id: str | None = None, method: str = "mock_upi", actor_id: str | None = None) -> tuple[Payment, Commission | None, Settlement | None]:
    """
    Idempotently finalize a verified successful payment:
    - Marks payment successful
    - Records 10% Commission (unique constraint on payment_id & order_id prevents duplicates)
    - Records 90% Seller Settlement allocation
    - Updates Order status & paid_amount
    - Marks reserved inventory sold
    """
    if payment.status == "successful":
        comm = Commission.query.filter_by(order_id=payment.order_id).first()
        sett = Settlement.query.filter_by(order_id=payment.order_id).first()
        return payment, comm, sett

    order = db.session.get(Order, payment.order_id)
    if not order:
        raise APIError("Associated order not found.", 404, "ORDER_NOT_FOUND")

    now = utcnow()
    payment.status = "successful"
    payment.provider_payment_id = provider_payment_id or payment.provider_payment_id or f"PAY_{uuid.uuid4().hex[:12].upper()}"
    payment.payment_method = method
    payment.paid_at = now
    payment.reconciliation_status = "matched"

    order.paid_amount = to_decimal(order.paid_amount) + to_decimal(payment.amount)
    if order.paid_amount >= to_decimal(order.total_amount):
        old_status = order.status
        order.payment_status = "successful"
        order.status = "paid"
        order.settlement_status = "allocated"
        db.session.add(OrderStatusHistory(
            order_id=order.id,
            from_status=old_status,
            to_status="paid",
            actor_id=actor_id,
            reason=f"Verified payment {payment.provider_payment_id} received ({'MOCK TEST' if payment.is_mock else 'LIVE'})",
        ))
        mark_inventory_sold_for_order(order, actor_id=actor_id)
    else:
        order.payment_status = "partially_paid"

    # Idempotent commission creation
    comm = Commission.query.filter_by(order_id=order.id).first()
    if not comm:
        first_item = order.items[0] if order.items else None
        cat_id = first_item.listing.category_id if first_item and first_item.listing else None
        comm = Commission(
            order_id=order.id,
            payment_id=payment.id,
            seller_id=order.seller_id,
            category_id=cat_id,
            currency=order.currency,
            eligible_sale_amount=order.eligible_amount,
            commission_rate=order.commission_rate,
            gross_commission=order.commission_amount,
            refunded_commission=Decimal("0.00"),
            net_commission=order.commission_amount,
            processing_cost_borne=Decimal("0.00"),
            seller_allocation=order.seller_allocation,
            seller_adjustment=Decimal("0.00"),
            status="recognized",
            is_mock=payment.is_mock,
            effective_at=now,
        )
        db.session.add(comm)

    # Idempotent settlement allocation
    sett = Settlement.query.filter_by(order_id=order.id).first()
    if not sett:
        sett = Settlement(
            order_id=order.id,
            payment_id=payment.id,
            seller_id=order.seller_id,
            provider=payment.provider,
            provider_transfer_ref=f"SETT_{uuid.uuid4().hex[:10].upper()}" if payment.is_mock else None,
            currency=order.currency,
            gross_seller_share=order.seller_allocation,
            adjustments=Decimal("0.00"),
            net_payable=order.seller_allocation,
            status="allocated",
            notes="Allocated upon verified payment (90% seller share). Pending payout settlement.",
            is_mock=payment.is_mock,
        )
        db.session.add(sett)

    create_notification(
        order.buyer_id,
        "payment_success",
        "Payment confirmed",
        f"Payment of ₹{payment.amount} for order {order.order_number} is confirmed.",
        link=f"/buyer/orders/{order.id}",
        send_email=True,
    )
    create_notification(
        order.seller_id,
        "payment_success",
        "Order paid — Prepare handover",
        f"Buyer paid ₹{payment.amount} for order {order.order_number}. Your estimated share: ₹{order.seller_allocation} (after 10% commission of ₹{order.commission_amount}).",
        link=f"/seller/orders/{order.id}",
        send_email=True,
    )
    db.session.flush()
    return payment, comm, sett


def process_refund_approval(refund: Refund, admin_id: str, admin_note: str | None = None) -> Refund:
    """Process an approved refund through the configured provider, reversing commission & adjusting settlement."""
    validate_transition("refund", refund.status, "processing")
    payment = db.session.get(Payment, refund.payment_id)
    order = db.session.get(Order, refund.order_id)
    if not payment or not order:
        raise APIError("Payment or order not found.", 404, "NOT_FOUND")

    provider = get_payment_provider()
    refund.status = "processing"
    refund.reviewed_by_id = admin_id
    refund.admin_note = admin_note

    res = provider.initiate_refund(
        provider_payment_id=payment.provider_payment_id or "",
        amount=refund.amount,
        reason=refund.reason,
        idempotency_key=refund.idempotency_key,
    )
    refund.provider_refund_id = res.get("provider_refund_id")

    if res.get("status") == "completed":
        refund.status = "completed"
        refund.processed_at = utcnow()

        comm = Commission.query.filter_by(order_id=order.id).first()
        if comm:
            calc = calculate_proportional_refund(
                refund.amount,
                order.eligible_amount,
                comm.gross_commission,
                comm.seller_allocation,
            )
            refund.commission_reversal = calc["commission_reversal"]
            refund.seller_adjustment = calc["seller_adjustment"]
            comm.refunded_commission = to_decimal(comm.refunded_commission) + calc["commission_reversal"]
            comm.net_commission = max(Decimal("0.00"), to_decimal(comm.gross_commission) - to_decimal(comm.refunded_commission))
            comm.seller_adjustment = to_decimal(comm.seller_adjustment) + calc["seller_adjustment"]
            comm.status = "reversed" if comm.net_commission == Decimal("0.00") else "partially_reversed"

        sett = Settlement.query.filter_by(order_id=order.id).first()
        if sett:
            sett.adjustments = to_decimal(sett.adjustments) - to_decimal(refund.seller_adjustment)
            sett.net_payable = max(Decimal("0.00"), to_decimal(sett.gross_seller_share) + to_decimal(sett.adjustments))
            sett.status = "reversed" if sett.net_payable == Decimal("0.00") else "adjusted"
            sett.notes = f"Adjusted for refund {refund.provider_refund_id}"

        if to_decimal(refund.amount) >= to_decimal(payment.amount):
            payment.status = "refunded"
            order.payment_status = "refunded"
            order.status = "refunded"
            order.settlement_status = "reversed"
            release_inventory_for_order(order, actor_id=admin_id, reason=f"Full refund completed ({refund.provider_refund_id})")
        else:
            payment.status = "partially_refunded"
            order.payment_status = "partially_refunded"

        create_notification(
            order.buyer_id,
            "refund_processed",
            "Refund processed",
            f"Refund of ₹{refund.amount} for order {order.order_number} has been processed.",
            link=f"/buyer/orders/{order.id}",
        )
        create_notification(
            order.seller_id,
            "refund_processed",
            "Order refund adjustment",
            f"A refund of ₹{refund.amount} was processed for order {order.order_number}. Settlement adjusted by ₹{refund.seller_adjustment}.",
            link=f"/seller/settlements",
        )
    else:
        refund.status = "failed"
        refund.admin_note = (admin_note or "") + " | Provider refund failed."

    log_audit(
        action="refund_processed",
        resource_type="refund",
        resource_id=refund.id,
        actor_id=admin_id,
        actor_role="admin",
        new_value={"status": refund.status, "amount": str(refund.amount), "commission_reversal": str(refund.commission_reversal)},
        reason=admin_note or refund.reason,
    )
    db.session.flush()
    return refund
