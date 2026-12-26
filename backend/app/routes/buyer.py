from datetime import datetime, timedelta, timezone
from decimal import Decimal
from flask import Blueprint, g, request
from sqlalchemy import desc
from app.extensions import db
from app.models import (
    Cart,
    CartItem,
    Favorite,
    Listing,
    NegotiationOffer,
    Notification,
    Order,
    Payment,
    PurchaseRequest,
    PurchaseRequestHistory,
    RecentlyViewed,
)
from app.services.domain import create_order_from_purchase_request
from app.utils.auth import buyer_required
from app.utils.money import to_decimal
from app.utils.notifications import create_notification
from app.utils.pagination import paginate_query
from app.utils.responses import APIError, success_response
from app.utils.security import sanitize_text
from app.utils.state_machine import validate_transition

buyer_bp = Blueprint("buyer", __name__, url_prefix="/api/v1")


def _utcnow():
    return datetime.now(timezone.utc)


def _get_or_create_cart(user_id: str) -> Cart:
    cart = Cart.query.filter_by(user_id=user_id).first()
    if not cart:
        cart = Cart(user_id=user_id)
        db.session.add(cart)
        db.session.flush()
    return cart


@buyer_bp.get("/buyer/dashboard")
@buyer_required
def buyer_dashboard():
    uid = g.current_user.id
    total_orders = Order.query.filter_by(buyer_id=uid).count()
    active_orders = Order.query.filter(
        Order.buyer_id == uid,
        Order.status.in_(["awaiting_payment", "paid", "confirmed", "ready_for_fulfillment", "fulfilled"]),
    ).count()
    completed_orders = Order.query.filter_by(buyer_id=uid, status="completed").count()
    pending_requests = PurchaseRequest.query.filter(
        PurchaseRequest.buyer_id == uid,
        PurchaseRequest.status.in_(["pending", "counter_offered"]),
    ).count()
    wishlist_count = Favorite.query.filter_by(user_id=uid).count()
    unread_notifications = Notification.query.filter_by(user_id=uid, is_read=False).count()

    recent_orders = Order.query.filter_by(buyer_id=uid).order_by(Order.created_at.desc()).limit(5).all()
    recent_notifs = Notification.query.filter_by(user_id=uid).order_by(Notification.created_at.desc()).limit(6).all()
    recently_viewed = (
        RecentlyViewed.query.filter_by(user_id=uid)
        .order_by(desc(RecentlyViewed.viewed_at))
        .limit(4)
        .all()
    )
    recommended = (
        Listing.query.filter(Listing.status == "active", Listing.deleted_at.is_(None))
        .order_by(Listing.created_at.desc())
        .limit(4)
        .all()
    )

    return success_response({
        "metrics": {
            "total_orders": total_orders,
            "pending_purchase_requests": pending_requests,
            "active_orders": active_orders,
            "completed_orders": completed_orders,
            "wishlist_count": wishlist_count,
            "unread_notifications": unread_notifications,
        },
        "recent_orders": [o.to_dict() for o in recent_orders],
        "recent_notifications": [n.to_dict() for n in recent_notifs],
        "recently_viewed": [rv.listing.to_dict() for rv in recently_viewed if rv.listing],
        "recommended_listings": [l.to_dict() for l in recommended],
    })


# ------------------------------------------------------------------
# Wishlist
# ------------------------------------------------------------------

@buyer_bp.get("/wishlist")
@buyer_required
def list_wishlist():
    favs = Favorite.query.filter_by(user_id=g.current_user.id).order_by(Favorite.created_at.desc()).all()
    return success_response([
        {
            "id": f.id,
            "listing_id": f.listing_id,
            "listing": f.listing.to_dict() if f.listing else None,
        }
        for f in favs
        if f.listing
    ])


@buyer_bp.post("/wishlist")
@buyer_required
def add_wishlist():
    data = request.get_json(silent=True) or {}
    listing_id = data.get("listing_id")
    lst = Listing.query.filter_by(id=listing_id).first()
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    existing = Favorite.query.filter_by(user_id=g.current_user.id, listing_id=listing_id).first()
    if existing:
        return success_response({"id": existing.id, "listing_id": listing_id}, message="Already saved in wishlist.")
    fav = Favorite(user_id=g.current_user.id, listing_id=listing_id)
    db.session.add(fav)
    db.session.commit()
    return success_response({"id": fav.id, "listing_id": listing_id}, message="Saved to wishlist.", status_code=201)


@buyer_bp.delete("/wishlist/<item_ref>")
@buyer_required
def remove_wishlist(item_ref: str):
    fav = Favorite.query.filter(
        Favorite.user_id == g.current_user.id,
        (Favorite.id == item_ref) | (Favorite.listing_id == item_ref),
    ).first()
    if not fav:
        raise APIError("Wishlist item not found.", 404, "NOT_FOUND")
    db.session.delete(fav)
    db.session.commit()
    return success_response(None, message="Removed from wishlist.")


# ------------------------------------------------------------------
# Cart
# ------------------------------------------------------------------

@buyer_bp.get("/cart")
@buyer_required
def get_cart():
    cart = _get_or_create_cart(g.current_user.id)
    items = [ci.to_dict() for ci in cart.items if ci.listing]
    total = sum((Decimal(i["subtotal"]) for i in items if i["is_available"]), Decimal("0.00"))
    return success_response({
        "id": cart.id,
        "items": items,
        "item_count": len(items),
        "estimated_total": str(total.quantize(Decimal("0.01"))),
    })


@buyer_bp.post("/cart/items")
@buyer_required
def add_cart_item():
    data = request.get_json(silent=True) or {}
    listing_id = data.get("listing_id")
    qty = max(1, int(data.get("quantity", 1)))

    lst = Listing.query.filter_by(id=listing_id, status="active").filter(Listing.deleted_at.is_(None)).first()
    if not lst:
        raise APIError("This listing is no longer available.", 409, "LISTING_UNAVAILABLE")
    if lst.seller_id == g.current_user.id:
        raise APIError("You cannot add your own listing to your cart.", 400, "SELF_PURCHASE_NOT_ALLOWED")

    allow_multi = bool(lst.category and lst.category.allow_multi_quantity)
    if not allow_multi:
        qty = 1

    avail = lst.inventory.available_quantity if lst.inventory else lst.quantity
    if qty > avail:
        raise APIError(f"Only {avail} unit(s) currently available.", 409, "INSUFFICIENT_INVENTORY")

    cart = _get_or_create_cart(g.current_user.id)
    existing = CartItem.query.filter_by(cart_id=cart.id, listing_id=lst.id).first()
    if existing:
        if not allow_multi:
            return success_response(existing.to_dict(), message="Individual animal is already in your cart.")
        existing.quantity = min(avail, existing.quantity + qty)
        db.session.commit()
        return success_response(existing.to_dict(), message="Cart quantity updated.")

    ci = CartItem(cart_id=cart.id, listing_id=lst.id, quantity=qty)
    db.session.add(ci)
    db.session.commit()
    return success_response(ci.to_dict(), message="Added to cart.", status_code=201)


@buyer_bp.patch("/cart/items/<item_id>")
@buyer_required
def update_cart_item(item_id: str):
    cart = _get_or_create_cart(g.current_user.id)
    ci = CartItem.query.filter_by(id=item_id, cart_id=cart.id).first()
    if not ci:
        raise APIError("Cart item not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    qty = max(1, int(data.get("quantity", 1)))
    if not (ci.listing.category and ci.listing.category.allow_multi_quantity):
        qty = 1
    avail = ci.listing.inventory.available_quantity if ci.listing.inventory else ci.listing.quantity
    if qty > avail:
        raise APIError(f"Only {avail} unit(s) available.", 409, "INSUFFICIENT_INVENTORY")
    ci.quantity = qty
    db.session.commit()
    return success_response(ci.to_dict(), message="Cart updated.")


@buyer_bp.delete("/cart/items/<item_id>")
@buyer_required
def remove_cart_item(item_id: str):
    cart = _get_or_create_cart(g.current_user.id)
    ci = CartItem.query.filter_by(id=item_id, cart_id=cart.id).first()
    if not ci:
        raise APIError("Cart item not found.", 404, "NOT_FOUND")
    db.session.delete(ci)
    db.session.commit()
    return success_response(None, message="Removed from cart.")


@buyer_bp.post("/cart/validate")
@buyer_required
def validate_cart():
    cart = _get_or_create_cart(g.current_user.id)
    issues = []
    valid_items = []
    for ci in cart.items:
        d = ci.to_dict()
        if not d["is_available"]:
            issues.append({"item_id": ci.id, "listing_id": ci.listing_id, "message": "This listing is no longer available."})
        else:
            valid_items.append(d)
    return success_response({"is_valid": len(issues) == 0, "issues": issues, "valid_items": valid_items})


# ------------------------------------------------------------------
# Purchase Requests (Buyer side)
# ------------------------------------------------------------------

@buyer_bp.get("/buyer/purchase-requests")
@buyer_required
def buyer_list_requests():
    status = request.args.get("status")
    query = PurchaseRequest.query.filter_by(buyer_id=g.current_user.id)
    if status and status != "all":
        query = query.filter(PurchaseRequest.status == status)
    query = query.order_by(PurchaseRequest.updated_at.desc())
    items, meta = paginate_query(query, default_per_page=20)
    return success_response([p.to_dict() for p in items], metadata=meta)


@buyer_bp.post("/buyer/purchase-requests")
@buyer_required
def buyer_create_request():
    data = request.get_json(silent=True) or {}
    listing_id = data.get("listing_id")
    lst = Listing.query.filter_by(id=listing_id).filter(Listing.deleted_at.is_(None)).first()
    if not lst or lst.status != "active":
        raise APIError("This listing is no longer available for purchase requests.", 409, "LISTING_UNAVAILABLE")
    if lst.seller_id == g.current_user.id:
        raise APIError("You cannot submit a purchase request for your own listing.", 400, "SELF_REQUEST_NOT_ALLOWED")

    qty = max(1, int(data.get("quantity", 1)))
    if not (lst.category and lst.category.allow_multi_quantity):
        qty = 1
    avail = lst.inventory.available_quantity if lst.inventory else lst.quantity
    if qty > avail:
        raise APIError(f"Only {avail} unit(s) currently available.", 409, "INSUFFICIENT_INVENTORY")

    proposed_price = to_decimal(data.get("proposed_price", lst.price))
    if not lst.negotiation_enabled:
        proposed_price = lst.price
    if proposed_price <= Decimal("0.00"):
        raise APIError("Proposed price must be greater than zero.", 400, "VALIDATION_ERROR")

    fulfillment = data.get("fulfillment_type", "collection")
    if fulfillment not in ("collection", "delivery"):
        fulfillment = "collection"
    if fulfillment == "delivery" and not lst.delivery_available:
        fulfillment = "collection"

    delivery_fee = lst.delivery_fee_estimate if fulfillment == "delivery" else Decimal("0.00")

    req_date = None
    if data.get("requested_date"):
        try:
            req_date = datetime.fromisoformat(str(data["requested_date"]).replace("Z", "+00:00"))
        except Exception:
            req_date = None

    pr = PurchaseRequest(
        listing_id=lst.id,
        buyer_id=g.current_user.id,
        seller_id=lst.seller_id,
        quantity=qty,
        original_listing_price=lst.price,
        requested_unit_price=proposed_price,
        currency="INR",
        fulfillment_type=fulfillment,
        delivery_address=sanitize_text(data.get("delivery_address"), 500) or None,
        delivery_fee=delivery_fee,
        requested_date=req_date,
        expires_at=_utcnow() + timedelta(days=7),
        message=sanitize_text(data.get("message"), 1500) or None,
        terms_accepted=bool(data.get("terms_accepted", True)),
        status="pending",
        last_actor_id=g.current_user.id,
    )
    db.session.add(pr)
    db.session.flush()

    db.session.add(NegotiationOffer(
        purchase_request_id=pr.id,
        offered_by_id=g.current_user.id,
        offered_by_role="buyer",
        unit_price=proposed_price,
        message=pr.message,
        status="active",
    ))
    db.session.add(PurchaseRequestHistory(
        purchase_request_id=pr.id,
        from_status=None,
        to_status="pending",
        actor_id=g.current_user.id,
        note=f"Buyer submitted purchase request at ₹{proposed_price}",
    ))

    # Remove from cart if present
    cart = Cart.query.filter_by(user_id=g.current_user.id).first()
    if cart:
        CartItem.query.filter_by(cart_id=cart.id, listing_id=lst.id).delete()

    create_notification(
        lst.seller_id,
        "new_purchase_request",
        "New purchase request received",
        f"{g.current_user.full_name} requested '{lst.title}' at ₹{proposed_price}.",
        link="/seller/purchase-requests",
        send_email=True,
    )
    db.session.commit()
    return success_response(pr.to_dict(), message="Purchase request submitted to seller.", status_code=201)


@buyer_bp.post("/buyer/purchase-requests/<pr_id>/accept-counter")
@buyer_required
def buyer_accept_counter_offer(pr_id: str):
    pr = PurchaseRequest.query.filter_by(id=pr_id, buyer_id=g.current_user.id).first()
    if not pr:
        raise APIError("Purchase request not found.", 404, "NOT_FOUND")
    if pr.status != "counter_offered":
        raise APIError("There is no active counter-offer to accept.", 409, "INVALID_STATE_TRANSITION")

    latest_offer = (
        NegotiationOffer.query.filter_by(purchase_request_id=pr.id, status="active")
        .order_by(NegotiationOffer.created_at.desc())
        .first()
    )
    if not latest_offer or latest_offer.offered_by_role != "seller":
        raise APIError("No seller counter-offer found.", 400, "NO_COUNTER_OFFER")

    latest_offer.status = "accepted"
    pr.agreed_unit_price = latest_offer.unit_price
    pr.status = "accepted"
    pr.last_actor_id = g.current_user.id
    db.session.add(PurchaseRequestHistory(
        purchase_request_id=pr.id,
        from_status="counter_offered",
        to_status="accepted",
        actor_id=g.current_user.id,
        note=f"Buyer accepted seller counter-offer of ₹{latest_offer.unit_price}",
    ))

    order = create_order_from_purchase_request(pr, actor_id=g.current_user.id)
    create_notification(
        pr.seller_id,
        "counter_offer_accepted",
        "Counter-offer accepted",
        f"Buyer accepted your counter-offer of ₹{latest_offer.unit_price}. Order {order.order_number} created.",
        link=f"/seller/orders/{order.id}",
    )
    db.session.commit()
    return success_response({"purchase_request": pr.to_dict(), "order": order.to_dict()}, message="Counter-offer accepted. Order created!")


@buyer_bp.patch("/buyer/purchase-requests/<pr_id>/cancel")
@buyer_required
def buyer_cancel_request(pr_id: str):
    pr = PurchaseRequest.query.filter_by(id=pr_id, buyer_id=g.current_user.id).first()
    if not pr:
        raise APIError("Purchase request not found.", 404, "NOT_FOUND")
    validate_transition("purchase_request", pr.status, "cancelled")
    old = pr.status
    pr.status = "cancelled"
    pr.last_actor_id = g.current_user.id
    db.session.add(PurchaseRequestHistory(
        purchase_request_id=pr.id, from_status=old, to_status="cancelled", actor_id=g.current_user.id, note="Cancelled by buyer"
    ))
    db.session.commit()
    return success_response(pr.to_dict(), message="Purchase request cancelled.")


@buyer_bp.get("/buyer/orders")
@buyer_required
def buyer_list_orders():
    status = request.args.get("status")
    query = Order.query.filter_by(buyer_id=g.current_user.id)
    if status and status != "all":
        query = query.filter(Order.status == status)
    query = query.order_by(Order.created_at.desc())
    items, meta = paginate_query(query, default_per_page=20)
    return success_response([o.to_dict(include_details=True) for o in items], metadata=meta)


@buyer_bp.get("/buyer/orders/<order_id>")
@buyer_required
def buyer_get_order(order_id: str):
    order = Order.query.filter_by(id=order_id, buyer_id=g.current_user.id).first()
    if not order:
        raise APIError("Order not found.", 404, "NOT_FOUND")
    return success_response(order.to_dict(include_details=True))


@buyer_bp.get("/buyer/payments")
@buyer_required
def buyer_list_payments():
    query = Payment.query.filter_by(buyer_id=g.current_user.id).order_by(Payment.created_at.desc())
    items, meta = paginate_query(query, default_per_page=20)
    return success_response([p.to_dict() for p in items], metadata=meta)
