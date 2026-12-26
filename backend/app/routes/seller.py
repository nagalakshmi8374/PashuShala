from datetime import datetime, timezone
from decimal import Decimal
from flask import Blueprint, g, request
from sqlalchemy import func
from app.extensions import db
from app.models import (
    CollectionDetail,
    Commission,
    Delivery,
    DeliveryStatusHistory,
    Inventory,
    InventoryTransaction,
    Listing,
    Message,
    NegotiationOffer,
    Order,
    OrderStatusHistory,
    PurchaseRequest,
    PurchaseRequestHistory,
    Settlement,
)
from app.services.domain import create_order_from_purchase_request
from app.utils.auth import seller_required
from app.utils.money import fmt_money, to_decimal
from app.utils.notifications import create_notification
from app.utils.pagination import paginate_query
from app.utils.responses import APIError, success_response
from app.utils.security import sanitize_text
from app.utils.state_machine import validate_transition

seller_bp = Blueprint("seller", __name__, url_prefix="/api/v1/seller")


def _utcnow():
    return datetime.now(timezone.utc)


@seller_bp.get("/dashboard")
@seller_required
def seller_dashboard():
    sid = g.current_user.id
    listings = Listing.query.filter_by(seller_id=sid).filter(Listing.deleted_at.is_(None)).all()
    total_listings = len(listings)
    active_listings = sum(1 for l in listings if l.status == "active")
    pending_approval = sum(1 for l in listings if l.status in ("submitted", "under_review"))
    rejected_listings = sum(1 for l in listings if l.status == "rejected")

    invs = Inventory.query.filter_by(seller_id=sid).all()
    available_animals = sum(i.available_quantity for i in invs)
    reserved_animals = sum(i.reserved_quantity for i in invs)
    sold_animals = sum(i.sold_quantity for i in invs)

    new_requests = PurchaseRequest.query.filter(
        PurchaseRequest.seller_id == sid,
        PurchaseRequest.status.in_(["pending", "counter_offered"]),
    ).count()
    active_orders = Order.query.filter(
        Order.seller_id == sid,
        Order.status.in_(["awaiting_payment", "paid", "confirmed", "ready_for_fulfillment", "fulfilled"]),
    ).count()
    completed_orders = Order.query.filter_by(seller_id=sid, status="completed").count()

    comms = Commission.query.filter_by(seller_id=sid).all()
    gross_sales = sum((to_decimal(c.eligible_sale_amount) for c in comms), Decimal("0.00"))
    total_commission = sum((to_decimal(c.net_commission) for c in comms), Decimal("0.00"))
    seller_earnings = sum((to_decimal(c.seller_allocation) - to_decimal(c.seller_adjustment) for c in comms), Decimal("0.00"))

    setts = Settlement.query.filter_by(seller_id=sid).all()
    pending_settlements = sum((to_decimal(s.net_payable) for s in setts if s.status in ("pending", "allocated", "processing")), Decimal("0.00"))
    settled_amount = sum((to_decimal(s.net_payable) for s in setts if s.status == "settled"), Decimal("0.00"))

    recent_orders = Order.query.filter_by(seller_id=sid).order_by(Order.created_at.desc()).limit(5).all()
    recent_requests = PurchaseRequest.query.filter_by(seller_id=sid).order_by(PurchaseRequest.created_at.desc()).limit(5).all()

    return success_response({
        "metrics": {
            "total_listings": total_listings,
            "active_listings": active_listings,
            "pending_approval": pending_approval,
            "rejected_listings": rejected_listings,
            "available_animals": available_animals,
            "reserved_animals": reserved_animals,
            "sold_animals": sold_animals,
            "new_purchase_requests": new_requests,
            "active_orders": active_orders,
            "completed_orders": completed_orders,
            "gross_sales": fmt_money(gross_sales),
            "platform_commission": fmt_money(total_commission),
            "seller_earnings": fmt_money(seller_earnings),
            "pending_settlements": fmt_money(pending_settlements),
            "settled_amount": fmt_money(settled_amount),
        },
        "recent_orders": [o.to_dict() for o in recent_orders],
        "recent_requests": [r.to_dict() for r in recent_requests],
    })


@seller_bp.get("/inventory")
@seller_required
def seller_inventory():
    invs = Inventory.query.filter_by(seller_id=g.current_user.id).order_by(Inventory.updated_at.desc()).all()
    return success_response([i.to_dict(include_history=True) for i in invs])


@seller_bp.patch("/inventory/<inv_id>")
@seller_required
def seller_update_inventory(inv_id: str):
    inv = Inventory.query.filter_by(id=inv_id, seller_id=g.current_user.id).first()
    if not inv:
        raise APIError("Inventory record not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    if "available_quantity" in data:
        new_avail = max(0, int(data["available_quantity"]))
        delta = new_avail - inv.available_quantity
        inv.available_quantity = new_avail
        inv.total_quantity = inv.available_quantity + inv.reserved_quantity + inv.sold_quantity + inv.unavailable_quantity
        inv.status = "available" if inv.available_quantity > 0 else ("reserved" if inv.reserved_quantity > 0 else "unavailable")
        db.session.add(InventoryTransaction(
            inventory_id=inv.id,
            actor_id=g.current_user.id,
            transaction_type="restock" if delta > 0 else "unavailable",
            quantity_delta=delta,
            notes=sanitize_text(data.get("notes", "Updated by seller"), 300),
        ))
    db.session.commit()
    return success_response(inv.to_dict(include_history=True), message="Inventory updated.")


@seller_bp.get("/purchase-requests")
@seller_required
def seller_list_requests():
    status = request.args.get("status")
    query = PurchaseRequest.query.filter_by(seller_id=g.current_user.id)
    if status and status != "all":
        query = query.filter(PurchaseRequest.status == status)
    query = query.order_by(PurchaseRequest.updated_at.desc())
    items, meta = paginate_query(query, default_per_page=20)
    return success_response([p.to_dict() for p in items], metadata=meta)


@seller_bp.post("/purchase-requests/<pr_id>/accept")
@seller_required
def seller_accept_request(pr_id: str):
    pr = PurchaseRequest.query.filter_by(id=pr_id, seller_id=g.current_user.id).first()
    if not pr:
        raise APIError("Purchase request not found.", 404, "NOT_FOUND")
    validate_transition("purchase_request", pr.status, "accepted")

    # Lock in latest price
    pr.agreed_unit_price = pr.requested_unit_price
    pr.status = "accepted"
    pr.last_actor_id = g.current_user.id
    for offer in pr.offers:
        if offer.status == "active":
            offer.status = "accepted"

    db.session.add(PurchaseRequestHistory(
        purchase_request_id=pr.id,
        from_status="pending",
        to_status="accepted",
        actor_id=g.current_user.id,
        note=f"Seller accepted request at ₹{pr.agreed_unit_price}",
    ))

    order = create_order_from_purchase_request(pr, actor_id=g.current_user.id)
    db.session.commit()
    return success_response({"purchase_request": pr.to_dict(), "order": order.to_dict(include_details=True)}, message="Purchase request accepted. Order created and inventory reserved!")


@seller_bp.post("/purchase-requests/<pr_id>/reject")
@seller_required
def seller_reject_request(pr_id: str):
    pr = PurchaseRequest.query.filter_by(id=pr_id, seller_id=g.current_user.id).first()
    if not pr:
        raise APIError("Purchase request not found.", 404, "NOT_FOUND")
    validate_transition("purchase_request", pr.status, "rejected")
    data = request.get_json(silent=True) or {}
    reason = sanitize_text(data.get("reason", "Seller declined the request."), 500)
    old = pr.status
    pr.status = "rejected"
    pr.last_actor_id = g.current_user.id
    for offer in pr.offers:
        if offer.status == "active":
            offer.status = "rejected"
    db.session.add(PurchaseRequestHistory(
        purchase_request_id=pr.id, from_status=old, to_status="rejected", actor_id=g.current_user.id, note=reason
    ))
    create_notification(
        pr.buyer_id, "request_rejected", "Purchase request declined",
        f"Your request for '{pr.listing.title if pr.listing else 'listing'}' was declined. {reason}",
        link="/buyer/purchase-requests",
    )
    db.session.commit()
    return success_response(pr.to_dict(), message="Purchase request rejected.")


@seller_bp.post("/purchase-requests/<pr_id>/counter-offer")
@seller_required
def seller_counter_offer(pr_id: str):
    pr = PurchaseRequest.query.filter_by(id=pr_id, seller_id=g.current_user.id).first()
    if not pr:
        raise APIError("Purchase request not found.", 404, "NOT_FOUND")
    validate_transition("purchase_request", pr.status, "counter_offered")
    data = request.get_json(silent=True) or {}
    counter_price = to_decimal(data.get("unit_price"))
    if counter_price <= Decimal("0.00"):
        raise APIError("Enter a valid counter-offer price.", 400, "VALIDATION_ERROR")

    for offer in pr.offers:
        if offer.status == "active":
            offer.status = "superseded"

    offer = NegotiationOffer(
        purchase_request_id=pr.id,
        offered_by_id=g.current_user.id,
        offered_by_role="seller",
        unit_price=counter_price,
        message=sanitize_text(data.get("message"), 1000) or None,
        status="active",
    )
    db.session.add(offer)
    old = pr.status
    pr.status = "counter_offered"
    pr.last_actor_id = g.current_user.id
    db.session.add(PurchaseRequestHistory(
        purchase_request_id=pr.id,
        from_status=old,
        to_status="counter_offered",
        actor_id=g.current_user.id,
        note=f"Seller sent counter-offer of ₹{counter_price}",
    ))
    create_notification(
        pr.buyer_id,
        "counter_offer_received",
        "Counter-offer received",
        f"Seller countered with ₹{counter_price} for '{pr.listing.title if pr.listing else 'listing'}'.",
        link="/buyer/purchase-requests",
    )
    db.session.commit()
    return success_response(pr.to_dict(), message="Counter-offer sent to buyer.")


@seller_bp.get("/orders")
@seller_required
def seller_list_orders():
    status = request.args.get("status")
    query = Order.query.filter_by(seller_id=g.current_user.id)
    if status and status != "all":
        query = query.filter(Order.status == status)
    query = query.order_by(Order.created_at.desc())
    items, meta = paginate_query(query, default_per_page=20)
    return success_response([o.to_dict(include_details=True) for o in items], metadata=meta)


@seller_bp.post("/orders/<order_id>/fulfill")
@seller_required
def seller_update_fulfillment(order_id: str):
    order = Order.query.filter_by(id=order_id, seller_id=g.current_user.id).first()
    if not order:
        raise APIError("Order not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    target = data.get("status", "ready_for_fulfillment")
    note = sanitize_text(data.get("note"), 500)

    if target == "confirm_handover":
        validate_transition("order", order.status, "fulfilled")
        old = order.status
        order.status = "fulfilled"
        if order.collection:
            order.collection.status = "ready"
            order.collection.seller_handover_at = _utcnow()
            order.collection.notes = note or order.collection.notes
        if order.delivery:
            order.delivery.status = "delivered"
            order.delivery.delivered_at = _utcnow()
            db.session.add(DeliveryStatusHistory(delivery_id=order.delivery.id, status="delivered", note=note or "Handover confirmed by seller", actor_id=g.current_user.id))
        db.session.add(OrderStatusHistory(order_id=order.id, from_status=old, to_status="fulfilled", actor_id=g.current_user.id, reason=note or "Seller confirmed handover"))
        create_notification(
            order.buyer_id, "order_updated", "Seller confirmed handover",
            f"Seller marked order {order.order_number} as handed over / delivered. Please confirm receipt.",
            link=f"/buyer/orders/{order.id}",
        )
    else:
        validate_transition("order", order.status, target)
        old = order.status
        order.status = target
        if order.delivery and data.get("delivery_status"):
            order.delivery.status = sanitize_text(data["delivery_status"], 30)
            if data.get("transport_details"):
                order.delivery.transport_details = sanitize_text(data["transport_details"], 500)
            if data.get("welfare_acknowledged"):
                order.delivery.welfare_acknowledged = True
            db.session.add(DeliveryStatusHistory(delivery_id=order.delivery.id, status=order.delivery.status, note=note, actor_id=g.current_user.id))
        db.session.add(OrderStatusHistory(order_id=order.id, from_status=old, to_status=target, actor_id=g.current_user.id, reason=note or f"Status updated to {target}"))
        create_notification(
            order.buyer_id, "order_updated", "Order status updated",
            f"Order {order.order_number} is now '{target.replace('_', ' ')}'.",
            link=f"/buyer/orders/{order.id}",
        )

    db.session.commit()
    return success_response(order.to_dict(include_details=True), message="Order fulfillment updated.")


@seller_bp.get("/earnings")
@seller_required
def seller_earnings():
    sid = g.current_user.id
    comms = Commission.query.filter_by(seller_id=sid).order_by(Commission.effective_at.desc()).all()
    setts = Settlement.query.filter_by(seller_id=sid).order_by(Settlement.created_at.desc()).all()

    gross_sales = sum((to_decimal(c.eligible_sale_amount) for c in comms), Decimal("0.00"))
    total_commission = sum((to_decimal(c.gross_commission) for c in comms), Decimal("0.00"))
    refunded_commission = sum((to_decimal(c.refunded_commission) for c in comms), Decimal("0.00"))
    seller_allocation = sum((to_decimal(c.seller_allocation) for c in comms), Decimal("0.00"))
    refund_adjustments = sum((to_decimal(c.seller_adjustment) for c in comms), Decimal("0.00"))
    net_earnings = max(Decimal("0.00"), seller_allocation - refund_adjustments)
    pending_settlement = sum((to_decimal(s.net_payable) for s in setts if s.status in ("pending", "allocated", "processing")), Decimal("0.00"))
    settled_amount = sum((to_decimal(s.net_payable) for s in setts if s.status == "settled"), Decimal("0.00"))

    # Monthly series for chart
    monthly: dict[str, dict[str, Decimal]] = {}
    for c in comms:
        key = c.effective_at.strftime("%Y-%m") if c.effective_at else "unknown"
        if key not in monthly:
            monthly[key] = {"gross": Decimal("0.00"), "commission": Decimal("0.00"), "earnings": Decimal("0.00")}
        monthly[key]["gross"] += to_decimal(c.eligible_sale_amount)
        monthly[key]["commission"] += to_decimal(c.net_commission)
        monthly[key]["earnings"] += max(Decimal("0.00"), to_decimal(c.seller_allocation) - to_decimal(c.seller_adjustment))

    chart = [
        {"month": k, "gross_sales": float(v["gross"]), "commission": float(v["commission"]), "seller_earnings": float(v["earnings"])}
        for k, v in sorted(monthly.items())
    ]

    return success_response({
        "summary": {
            "gross_sales": fmt_money(gross_sales),
            "platform_commission": fmt_money(total_commission),
            "refunded_commission": fmt_money(refunded_commission),
            "seller_allocation": fmt_money(seller_allocation),
            "refund_adjustments": fmt_money(refund_adjustments),
            "net_earnings": fmt_money(net_earnings),
            "pending_settlement": fmt_money(pending_settlement),
            "settled_amount": fmt_money(settled_amount),
        },
        "chart": chart,
        "breakdown": [c.to_dict() for c in comms],
    })


@seller_bp.get("/settlements")
@seller_required
def seller_settlements():
    setts = Settlement.query.filter_by(seller_id=g.current_user.id).order_by(Settlement.created_at.desc()).all()
    return success_response([s.to_dict() for s in setts])
