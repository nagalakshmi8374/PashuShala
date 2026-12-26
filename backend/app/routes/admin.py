from datetime import datetime, timedelta, timezone
from decimal import Decimal
from flask import Blueprint, g, request
from sqlalchemy import func, or_
from app.extensions import db
from app.models import (
    Advertisement,
    AdvertisementPackage,
    Announcement,
    AuditLog,
    Category,
    Commission,
    Complaint,
    FraudReport,
    Inventory,
    Listing,
    ListingReport,
    ListingStatusHistory,
    Order,
    Payment,
    PlatformSetting,
    PurchaseRequest,
    ReconciliationRecord,
    Refund,
    Review,
    Role,
    Settlement,
    User,
    UserProfile,
    UserRole,
    VerificationRecord,
)
from app.services.domain import expire_outdated_advertisements, process_refund_approval
from app.utils.audit import log_audit
from app.utils.auth import admin_required
from app.utils.csv_export import csv_response
from app.utils.money import fmt_money, to_decimal
from app.utils.notifications import create_notification
from app.utils.pagination import paginate_query
from app.utils.responses import APIError, success_response
from app.utils.security import sanitize_text
from app.utils.state_machine import validate_transition

admin_bp = Blueprint("admin", __name__, url_prefix="/api/v1/admin")


def _utcnow():
    return datetime.now(timezone.utc)


@admin_bp.get("/dashboard")
@admin_required
def admin_dashboard():
    expire_outdated_advertisements()
    db.session.commit()

    users = User.query.filter(User.deleted_at.is_(None)).all()
    total_users = len(users)
    buyers_count = sum(1 for u in users if "buyer" in u.role_names)
    sellers_count = sum(1 for u in users if "seller" in u.role_names)
    both_roles_count = sum(1 for u in users if "buyer" in u.role_names and "seller" in u.role_names)
    active_users = sum(1 for u in users if u.status == "active")

    pending_verifs = VerificationRecord.query.filter_by(status="pending").count()
    pending_ads = Advertisement.query.filter_by(status="pending").count()
    active_ads = Advertisement.query.filter_by(status="active").count()

    listings = Listing.query.filter(Listing.deleted_at.is_(None)).all()
    total_listings = len(listings)
    active_listings = sum(1 for l in listings if l.status == "active")
    pending_listings = sum(1 for l in listings if l.status in ("submitted", "under_review"))
    rejected_listings = sum(1 for l in listings if l.status == "rejected")

    invs = Inventory.query.all()
    available_animals = sum(i.available_quantity for i in invs)
    reserved_animals = sum(i.reserved_quantity for i in invs)
    sold_animals = sum(i.sold_quantity for i in invs)

    orders = Order.query.all()
    total_orders = len(orders)
    completed_orders = sum(1 for o in orders if o.status == "completed")
    cancelled_orders = sum(1 for o in orders if o.status == "cancelled")

    comms = Commission.query.all()
    gtv = sum((to_decimal(c.eligible_sale_amount) for c in comms), Decimal("0.00"))
    gross_commission = sum((to_decimal(c.gross_commission) for c in comms), Decimal("0.00"))
    net_commission = sum((to_decimal(c.net_commission) for c in comms), Decimal("0.00"))
    seller_payable = sum((to_decimal(c.seller_allocation) - to_decimal(c.seller_adjustment) for c in comms), Decimal("0.00"))

    setts = Settlement.query.all()
    pending_settlements = sum((to_decimal(s.net_payable) for s in setts if s.status in ("pending", "allocated", "processing")), Decimal("0.00"))

    refunds_total = sum((to_decimal(r.amount) for r in Refund.query.filter_by(status="completed").all()), Decimal("0.00"))
    open_complaints = Complaint.query.filter(Complaint.status.in_(["open", "under_review", "escalated", "reopened"])).count()
    open_fraud_reports = FraudReport.query.filter(FraudReport.status.in_(["open", "investigating"])).count()

    # Category distribution chart
    cat_counts = (
        db.session.query(Category.name, func.count(Listing.id))
        .outerjoin(Listing, (Listing.category_id == Category.id) & (Listing.deleted_at.is_(None)))
        .filter(Category.is_archived == False)  # noqa: E712
        .group_by(Category.name)
        .order_by(func.count(Listing.id).desc())
        .limit(8)
        .all()
    )

    # Order & revenue series by date (last 14 buckets from real DB)
    daily_map: dict[str, dict] = {}
    for o in orders:
        key = o.created_at.strftime("%b %d") if o.created_at else "Unknown"
        if key not in daily_map:
            daily_map[key] = {"label": key, "orders": 0, "gtv": 0.0, "commission": 0.0}
        daily_map[key]["orders"] += 1
        if o.payment_status == "successful":
            daily_map[key]["gtv"] += float(to_decimal(o.eligible_amount))
            daily_map[key]["commission"] += float(to_decimal(o.commission_amount))

    # Payment success rate
    all_payments = Payment.query.all()
    paid_ok = sum(1 for p in all_payments if p.status == "successful")
    payment_success_rate = round((paid_ok / len(all_payments)) * 100, 1) if all_payments else 0.0
    cancellation_rate = round((cancelled_orders / total_orders) * 100, 1) if total_orders else 0.0

    return success_response({
        "metrics": {
            "total_users": total_users,
            "total_buyers": buyers_count,
            "total_sellers": sellers_count,
            "dual_role_users": both_roles_count,
            "active_users": active_users,
            "pending_seller_verifications": pending_verifs,
            "total_listings": total_listings,
            "active_listings": active_listings,
            "pending_listing_approvals": pending_listings,
            "rejected_listings": rejected_listings,
            "available_animals": available_animals,
            "reserved_animals": reserved_animals,
            "sold_animals": sold_animals,
            "total_orders": total_orders,
            "completed_orders": completed_orders,
            "cancelled_orders": cancelled_orders,
            "gross_transaction_value": fmt_money(gtv),
            "gross_commission": fmt_money(gross_commission),
            "net_commission": fmt_money(net_commission),
            "seller_payable": fmt_money(seller_payable),
            "pending_settlements": fmt_money(pending_settlements),
            "refunds_total": fmt_money(refunds_total),
            "active_advertisements": active_ads,
            "pending_advertisements": pending_ads,
            "open_complaints": open_complaints,
            "open_fraud_reports": open_fraud_reports,
            "payment_success_rate": payment_success_rate,
            "cancellation_rate": cancellation_rate,
        },
        "charts": {
            "category_distribution": [{"name": name, "count": count} for name, count in cat_counts],
            "revenue_series": list(daily_map.values()),
            "order_status_breakdown": [
                {"status": st, "count": sum(1 for o in orders if o.status == st)}
                for st in sorted({o.status for o in orders})
            ],
        },
    })


# ------------------------------------------------------------------
# Users & Seller Verification
# ------------------------------------------------------------------

@admin_bp.get("/users")
@admin_required
def admin_list_users():
    q = sanitize_text(request.args.get("q"), 120)
    role_filter = request.args.get("role")
    status_filter = request.args.get("status")

    query = User.query.filter(User.deleted_at.is_(None))
    if q:
        p = f"%{q}%"
        query = query.filter(or_(User.full_name.ilike(p), User.mobile.ilike(p), User.email.ilike(p)))
    if status_filter and status_filter != "all":
        query = query.filter(User.status == status_filter)
    query = query.order_by(User.created_at.desc())

    users = query.all()
    if role_filter and role_filter != "all":
        if role_filter == "both":
            users = [u for u in users if "buyer" in u.role_names and "seller" in u.role_names]
        else:
            users = [u for u in users if role_filter in u.role_names]

    return success_response([u.to_dict(include_private=True) for u in users])


@admin_bp.get("/users/<user_id>")
@admin_required
def admin_get_user(user_id: str):
    user = db.session.get(User, user_id)
    if not user:
        raise APIError("User not found.", 404, "NOT_FOUND")
    data = user.to_dict(include_private=True)
    data["listings_count"] = Listing.query.filter_by(seller_id=user.id).count()
    data["buyer_orders_count"] = Order.query.filter_by(buyer_id=user.id).count()
    data["seller_orders_count"] = Order.query.filter_by(seller_id=user.id).count()
    data["complaints_count"] = Complaint.query.filter_by(user_id=user.id).count()
    return success_response(data)


@admin_bp.patch("/users/<user_id>/status")
@admin_required
def admin_update_user_status(user_id: str):
    user = db.session.get(User, user_id)
    if not user:
        raise APIError("User not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    new_status = data.get("status")
    if new_status not in ("active", "suspended"):
        raise APIError("Status must be 'active' or 'suspended'.", 400, "VALIDATION_ERROR")
    reason = sanitize_text(data.get("reason"), 500)
    old = user.status
    user.status = new_status
    log_audit(
        action=f"user_{new_status}",
        resource_type="user",
        resource_id=user.id,
        actor_id=g.current_user.id,
        actor_role="admin",
        previous_value={"status": old},
        new_value={"status": new_status},
        reason=reason,
    )
    create_notification(
        user.id, "account_status", f"Account status updated: {new_status}",
        reason or f"Your account is now {new_status}.",
    )
    db.session.commit()
    return success_response(user.to_dict(include_private=True), message=f"User marked {new_status}.")


@admin_bp.get("/sellers/pending")
@admin_required
def admin_pending_sellers():
    verifs = VerificationRecord.query.order_by(VerificationRecord.created_at.desc()).all()
    return success_response([v.to_dict() for v in verifs])


@admin_bp.post("/sellers/<verif_or_user_id>/approve")
@admin_required
def admin_approve_seller(verif_or_user_id: str):
    data = request.get_json(silent=True) or {}
    rec = db.session.get(VerificationRecord, verif_or_user_id)
    user = db.session.get(User, rec.user_id) if rec else db.session.get(User, verif_or_user_id)
    if not user:
        raise APIError("Seller verification record not found.", 404, "NOT_FOUND")
    if not rec:
        rec = VerificationRecord.query.filter_by(user_id=user.id).order_by(VerificationRecord.created_at.desc()).first()
    reason = sanitize_text(data.get("reason", "Approved after identity & farm review"), 500)
    if rec:
        rec.status = "approved"
        rec.reviewer_id = g.current_user.id
        rec.review_reason = reason
        rec.reviewed_at = _utcnow()
    if user.profile:
        user.profile.seller_verification_status = "verified"
    log_audit("seller_approved", "user", user.id, actor_id=g.current_user.id, actor_role="admin", reason=reason)
    create_notification(user.id, "verification_updated", "Seller profile verified", "Your seller identity verification has been approved.", link="/seller/profile")
    db.session.commit()
    return success_response({"user": user.to_dict(include_private=True)}, message="Seller approved and marked verified.")


@admin_bp.post("/sellers/<verif_or_user_id>/reject")
@admin_required
def admin_reject_seller(verif_or_user_id: str):
    data = request.get_json(silent=True) or {}
    rec = db.session.get(VerificationRecord, verif_or_user_id)
    user = db.session.get(User, rec.user_id) if rec else db.session.get(User, verif_or_user_id)
    if not user:
        raise APIError("Seller verification record not found.", 404, "NOT_FOUND")
    reason = sanitize_text(data.get("reason", "Additional verification documents needed."), 500)
    if rec:
        rec.status = "rejected"
        rec.reviewer_id = g.current_user.id
        rec.review_reason = reason
        rec.reviewed_at = _utcnow()
    if user.profile:
        user.profile.seller_verification_status = "rejected"
    log_audit("seller_rejected", "user", user.id, actor_id=g.current_user.id, actor_role="admin", reason=reason)
    create_notification(user.id, "verification_updated", "Seller verification update", f"Verification was not approved: {reason}", link="/seller/profile")
    db.session.commit()
    return success_response({"user": user.to_dict(include_private=True)}, message="Seller verification rejected.")


# ------------------------------------------------------------------
# Categories
# ------------------------------------------------------------------

@admin_bp.get("/categories")
@admin_required
def admin_list_categories():
    cats = Category.query.filter_by(is_archived=False).order_by(Category.display_order.asc(), Category.name.asc()).all()
    return success_response([c.to_dict(include_fields=True) for c in cats])


@admin_bp.post("/categories")
@admin_required
def admin_create_category():
    data = request.get_json(silent=True) or {}
    name = sanitize_text(data.get("name"), 100)
    slug = sanitize_text(data.get("slug") or name.lower().replace(" ", "-"), 120)
    if not name or not slug:
        raise APIError("Name and slug are required.", 400, "VALIDATION_ERROR")
    if Category.query.filter_by(slug=slug).first():
        raise APIError("A category with that slug already exists.", 409, "DUPLICATE_SLUG")
    cat = Category(
        name=name,
        slug=slug,
        group_name=sanitize_text(data.get("group_name", "Livestock"), 60),
        parent_id=data.get("parent_id") or None,
        description=sanitize_text(data.get("description"), 1000) or None,
        image_url=sanitize_text(data.get("image_url"), 500) or None,
        display_order=int(data.get("display_order", 0)),
        is_enabled=bool(data.get("is_enabled", True)),
        is_restricted=bool(data.get("is_restricted", False)),
        allow_multi_quantity=bool(data.get("allow_multi_quantity", False)),
    )
    db.session.add(cat)
    log_audit("category_created", "category", slug, actor_id=g.current_user.id, actor_role="admin", new_value={"name": name})
    db.session.commit()
    return success_response(cat.to_dict(include_fields=True), message="Category created.", status_code=201)


@admin_bp.patch("/categories/<cat_id>")
@admin_required
def admin_update_category(cat_id: str):
    cat = db.session.get(Category, cat_id)
    if not cat:
        raise APIError("Category not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    for f in ("name", "group_name", "description", "image_url"):
        if f in data:
            setattr(cat, f, sanitize_text(data[f], 1000) or None)
    for b in ("is_enabled", "is_restricted", "allow_multi_quantity", "is_archived"):
        if b in data:
            setattr(cat, b, bool(data[b]))
    if "display_order" in data:
        cat.display_order = int(data["display_order"])
    log_audit("category_updated", "category", cat.id, actor_id=g.current_user.id, actor_role="admin", new_value=data)
    db.session.commit()
    return success_response(cat.to_dict(include_fields=True), message="Category updated.")


# ------------------------------------------------------------------
# Listings & Approvals
# ------------------------------------------------------------------

@admin_bp.get("/listings")
@admin_required
def admin_list_listings():
    status = request.args.get("status")
    q = sanitize_text(request.args.get("q"), 120)
    query = Listing.query.filter(Listing.deleted_at.is_(None))
    if status and status != "all":
        query = query.filter(Listing.status == status)
    if q:
        query = query.filter(or_(Listing.title.ilike(f"%{q}%"), Listing.breed.ilike(f"%{q}%")))
    query = query.order_by(Listing.created_at.desc())
    items, meta = paginate_query(query, default_per_page=25)
    return success_response([l.to_dict(include_private=True) for l in items], metadata=meta)


@admin_bp.get("/listings/pending")
@admin_required
def admin_pending_listings():
    items = (
        Listing.query.filter(Listing.status.in_(["submitted", "under_review"]), Listing.deleted_at.is_(None))
        .order_by(Listing.created_at.asc())
        .all()
    )
    return success_response([l.to_dict(include_private=True) for l in items])


@admin_bp.post("/listings/<listing_id>/approve")
@admin_required
def admin_approve_listing(listing_id: str):
    lst = db.session.get(Listing, listing_id)
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    reason = sanitize_text(data.get("reason", "Approved and published to marketplace."), 500)
    old = lst.status
    lst.status = "active"
    lst.published_at = _utcnow()
    lst.approved_by_id = g.current_user.id
    lst.moderation_reason = reason
    db.session.add(ListingStatusHistory(listing_id=lst.id, from_status=old, to_status="active", actor_id=g.current_user.id, reason=reason))
    log_audit("listing_approved", "listing", lst.id, actor_id=g.current_user.id, actor_role="admin", previous_value={"status": old}, new_value={"status": "active"}, reason=reason)
    create_notification(lst.seller_id, "listing_approved", "Listing approved & live!", f"Your listing '{lst.title}' is now active on FarmConnect.", link=f"/listing/{lst.id}")
    db.session.commit()
    return success_response(lst.to_dict(include_private=True), message="Listing approved and published.")


@admin_bp.post("/listings/<listing_id>/reject")
@admin_required
def admin_reject_listing(listing_id: str):
    lst = db.session.get(Listing, listing_id)
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    reason = sanitize_text(data.get("reason", "Does not meet listing guidelines."), 500)
    old = lst.status
    lst.status = "rejected"
    lst.moderation_reason = reason
    db.session.add(ListingStatusHistory(listing_id=lst.id, from_status=old, to_status="rejected", actor_id=g.current_user.id, reason=reason))
    log_audit("listing_rejected", "listing", lst.id, actor_id=g.current_user.id, actor_role="admin", previous_value={"status": old}, new_value={"status": "rejected"}, reason=reason)
    create_notification(lst.seller_id, "listing_rejected", "Listing rejected", f"'{lst.title}' was rejected: {reason}", link=f"/seller/listings/{lst.id}")
    db.session.commit()
    return success_response(lst.to_dict(include_private=True), message="Listing rejected.")


@admin_bp.post("/listings/<listing_id>/request-changes")
@admin_required
def admin_request_changes(listing_id: str):
    lst = db.session.get(Listing, listing_id)
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    reason = sanitize_text(data.get("reason", "Please update listing details before approval."), 500)
    old = lst.status
    lst.status = "changes_requested"
    lst.moderation_reason = reason
    db.session.add(ListingStatusHistory(listing_id=lst.id, from_status=old, to_status="changes_requested", actor_id=g.current_user.id, reason=reason))
    log_audit("listing_changes_requested", "listing", lst.id, actor_id=g.current_user.id, actor_role="admin", reason=reason)
    create_notification(lst.seller_id, "changes_requested", "Changes requested for listing", f"Please review '{lst.title}': {reason}", link=f"/seller/listings/{lst.id}/edit")
    db.session.commit()
    return success_response(lst.to_dict(include_private=True), message="Changes requested from seller.")


@admin_bp.post("/listings/<listing_id>/suspend")
@admin_required
def admin_suspend_listing(listing_id: str):
    lst = db.session.get(Listing, listing_id)
    if not lst:
        raise APIError("Listing not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    reason = sanitize_text(data.get("reason", "Suspended during moderation review."), 500)
    old = lst.status
    lst.status = "removed"
    lst.is_suspicious = True
    lst.moderation_reason = reason
    for ad in Advertisement.query.filter_by(listing_id=lst.id, status="active").all():
        ad.status = "removed"
    db.session.add(ListingStatusHistory(listing_id=lst.id, from_status=old, to_status="removed", actor_id=g.current_user.id, reason=reason))
    log_audit("listing_suspended", "listing", lst.id, actor_id=g.current_user.id, actor_role="admin", previous_value={"status": old}, new_value={"status": "removed"}, reason=reason)
    create_notification(lst.seller_id, "listing_suspended", "Listing suspended", f"Your listing '{lst.title}' was removed by moderation: {reason}", link="/seller/listings")
    db.session.commit()
    return success_response(lst.to_dict(include_private=True), message="Listing suspended and hidden publicly.")


# ------------------------------------------------------------------
# Inventory, Purchase Requests, Orders, Financials
# ------------------------------------------------------------------

@admin_bp.get("/inventory")
@admin_required
def admin_inventory():
    invs = Inventory.query.order_by(Inventory.updated_at.desc()).all()
    return success_response([i.to_dict(include_history=True) for i in invs])


@admin_bp.get("/purchase-requests")
@admin_required
def admin_purchase_requests():
    prs = PurchaseRequest.query.order_by(PurchaseRequest.updated_at.desc()).limit(100).all()
    return success_response([p.to_dict() for p in prs])


@admin_bp.get("/orders")
@admin_required
def admin_orders():
    status = request.args.get("status")
    query = Order.query
    if status and status != "all":
        query = query.filter_by(status=status)
    query = query.order_by(Order.created_at.desc())
    items, meta = paginate_query(query, default_per_page=25)
    return success_response([o.to_dict(include_details=True) for o in items], metadata=meta)


@admin_bp.get("/payments")
@admin_required
def admin_payments():
    payments = Payment.query.order_by(Payment.created_at.desc()).limit(100).all()
    return success_response([p.to_dict() for p in payments])


@admin_bp.post("/payments/reconcile")
@admin_required
def admin_reconcile_payments():
    payments = Payment.query.all()
    flagged = 0
    matched = 0
    for p in payments:
        comm = Commission.query.filter_by(payment_id=p.id).first()
        if p.status == "successful" and not comm:
            p.reconciliation_status = "mismatch"
            flagged += 1
            db.session.add(ReconciliationRecord(
                payment_id=p.id, internal_amount=p.amount, provider_amount=p.amount,
                internal_status=p.status, provider_status=p.status, status="mismatch",
                discrepancy_note="Successful payment missing commission record", checked_by_id=g.current_user.id,
            ))
        elif p.status == "successful" and comm:
            p.reconciliation_status = "matched"
            matched += 1
            db.session.add(ReconciliationRecord(
                payment_id=p.id, internal_amount=p.amount, provider_amount=p.amount,
                internal_status=p.status, provider_status=p.status, status="matched", checked_by_id=g.current_user.id,
            ))
    db.session.commit()
    return success_response({"matched": matched, "flagged": flagged}, message="Reconciliation check complete.")


@admin_bp.get("/commissions")
@admin_required
def admin_commissions():
    comms = Commission.query.order_by(Commission.effective_at.desc()).all()
    gross = sum((to_decimal(c.gross_commission) for c in comms), Decimal("0.00"))
    refunded = sum((to_decimal(c.refunded_commission) for c in comms), Decimal("0.00"))
    net = sum((to_decimal(c.net_commission) for c in comms), Decimal("0.00"))
    seller_total = sum((to_decimal(c.seller_allocation) - to_decimal(c.seller_adjustment) for c in comms), Decimal("0.00"))
    gtv = sum((to_decimal(c.eligible_sale_amount) for c in comms), Decimal("0.00"))

    by_category: dict[str, dict[str, Decimal]] = {}
    for c in comms:
        cname = c.category.name if c.category else "Uncategorized"
        if cname not in by_category:
            by_category[cname] = {"gtv": Decimal("0.00"), "commission": Decimal("0.00")}
        by_category[cname]["gtv"] += to_decimal(c.eligible_sale_amount)
        by_category[cname]["commission"] += to_decimal(c.net_commission)

    return success_response({
        "summary": {
            "gross_transaction_value": fmt_money(gtv),
            "gross_commission": fmt_money(gross),
            "refunded_commission": fmt_money(refunded),
            "net_commission": fmt_money(net),
            "seller_allocation_net": fmt_money(seller_total),
        },
        "by_category": [{"category": k, "gtv": float(v["gtv"]), "commission": float(v["commission"])} for k, v in by_category.items()],
        "records": [c.to_dict() for c in comms],
    })


@admin_bp.get("/settlements")
@admin_required
def admin_settlements():
    setts = Settlement.query.order_by(Settlement.created_at.desc()).all()
    return success_response([s.to_dict() for s in setts])


@admin_bp.patch("/settlements/<sett_id>")
@admin_required
def admin_update_settlement(sett_id: str):
    sett = db.session.get(Settlement, sett_id)
    if not sett:
        raise APIError("Settlement record not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    new_status = data.get("status")
    allowed = {"pending", "allocated", "on_hold", "processing", "settled", "failed", "reversed", "adjusted"}
    if new_status not in allowed:
        raise APIError("Invalid settlement status.", 400, "VALIDATION_ERROR")
    old = sett.status
    sett.status = new_status
    sett.notes = sanitize_text(data.get("notes", sett.notes), 500) or sett.notes
    if new_status == "settled":
        sett.settled_at = _utcnow()
        order = db.session.get(Order, sett.order_id)
        if order:
            order.settlement_status = "settled"
    log_audit("settlement_updated", "settlement", sett.id, actor_id=g.current_user.id, actor_role="admin", previous_value={"status": old}, new_value={"status": new_status}, reason=sett.notes)
    create_notification(sett.seller_id, "settlement_updated", f"Settlement {new_status}", f"Your settlement of ₹{sett.net_payable} is now '{new_status}'.", link="/seller/settlements")
    db.session.commit()
    return success_response(sett.to_dict(), message=f"Settlement updated to {new_status}.")


@admin_bp.get("/refunds")
@admin_required
def admin_refunds():
    refs = Refund.query.order_by(Refund.created_at.desc()).all()
    return success_response([r.to_dict() for r in refs])


@admin_bp.post("/refunds/<refund_id>/approve")
@admin_required
def admin_approve_refund(refund_id: str):
    ref = db.session.get(Refund, refund_id)
    if not ref:
        raise APIError("Refund not found.", 404, "NOT_FOUND")
    if ref.status == "completed":
        return success_response(ref.to_dict(), message="Refund already completed (duplicate prevented).")
    data = request.get_json(silent=True) or {}
    note = sanitize_text(data.get("admin_note", "Approved by admin"), 500)
    process_refund_approval(ref, admin_id=g.current_user.id, admin_note=note)
    db.session.commit()
    return success_response(ref.to_dict(), message=f"Refund {ref.status}.")


@admin_bp.post("/refunds/<refund_id>/reject")
@admin_required
def admin_reject_refund(refund_id: str):
    ref = db.session.get(Refund, refund_id)
    if not ref:
        raise APIError("Refund not found.", 404, "NOT_FOUND")
    validate_transition("refund", ref.status, "rejected")
    data = request.get_json(silent=True) or {}
    note = sanitize_text(data.get("admin_note", "Refund request declined."), 500)
    ref.status = "rejected"
    ref.reviewed_by_id = g.current_user.id
    ref.admin_note = note
    log_audit("refund_rejected", "refund", ref.id, actor_id=g.current_user.id, actor_role="admin", reason=note)
    db.session.commit()
    return success_response(ref.to_dict(), message="Refund request rejected.")


# ------------------------------------------------------------------
# Advertisements
# ------------------------------------------------------------------

@admin_bp.get("/advertisements")
@admin_required
def admin_list_ads():
    expire_outdated_advertisements()
    db.session.commit()
    ads = Advertisement.query.order_by(Advertisement.created_at.desc()).all()
    pkgs = AdvertisementPackage.query.order_by(AdvertisementPackage.duration_days.asc()).all()
    return success_response({
        "advertisements": [a.to_dict(include_listing=True) for a in ads],
        "packages": [p.to_dict() for p in pkgs],
    })


@admin_bp.post("/advertisements/<ad_id>/approve")
@admin_required
def admin_approve_ad(ad_id: str):
    ad = db.session.get(Advertisement, ad_id)
    if not ad:
        raise APIError("Advertisement not found.", 404, "NOT_FOUND")
    now = _utcnow()
    ad.status = "active"
    ad.approved_by_id = g.current_user.id
    if not ad.starts_at:
        ad.starts_at = now
    ends = ad.ends_at
    if ends and ends.tzinfo is None:
        ends = ends.replace(tzinfo=timezone.utc)
    if not ends or ends <= now:
        days = ad.package.duration_days if ad.package else 7
        ad.ends_at = now + timedelta(days=days)
    log_audit("advertisement_approved", "advertisement", ad.id, actor_id=g.current_user.id, actor_role="admin")
    create_notification(ad.seller_id, "advertisement_approved", "Advertisement approved!", f"Your featured ad for '{ad.listing.title if ad.listing else 'listing'}' is now live.", link="/seller/advertisements")
    db.session.commit()
    return success_response(ad.to_dict(include_listing=True), message="Advertisement approved and activated.")


@admin_bp.post("/advertisements/<ad_id>/reject")
@admin_required
def admin_reject_ad(ad_id: str):
    ad = db.session.get(Advertisement, ad_id)
    if not ad:
        raise APIError("Advertisement not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    ad.status = "rejected"
    ad.moderation_reason = sanitize_text(data.get("reason", "Rejected by admin"), 500)
    log_audit("advertisement_rejected", "advertisement", ad.id, actor_id=g.current_user.id, actor_role="admin", reason=ad.moderation_reason)
    db.session.commit()
    return success_response(ad.to_dict(include_listing=True), message="Advertisement rejected.")


@admin_bp.post("/advertisements/<ad_id>/pause")
@admin_required
def admin_pause_ad(ad_id: str):
    ad = db.session.get(Advertisement, ad_id)
    if not ad:
        raise APIError("Advertisement not found.", 404, "NOT_FOUND")
    ad.status = "paused" if ad.status == "active" else "active"
    db.session.commit()
    return success_response(ad.to_dict(include_listing=True), message=f"Advertisement {ad.status}.")


@admin_bp.post("/advertisements/expire-check")
@admin_required
def admin_run_ad_expiry():
    expired_count = expire_outdated_advertisements()
    db.session.commit()
    return success_response({"expired_count": expired_count}, message=f"Expiry check completed ({expired_count} expired).")


# ------------------------------------------------------------------
# Reviews, Complaints, Fraud Reports, Announcements
# ------------------------------------------------------------------

@admin_bp.get("/reviews")
@admin_required
def admin_reviews():
    revs = Review.query.order_by(Review.created_at.desc()).all()
    return success_response([r.to_dict() for r in revs])


@admin_bp.patch("/reviews/<review_id>")
@admin_required
def admin_moderate_review(review_id: str):
    rev = db.session.get(Review, review_id)
    if not rev:
        raise APIError("Review not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    if data.get("status") in ("approved", "hidden", "flagged"):
        rev.status = data["status"]
    rev.moderation_reason = sanitize_text(data.get("reason"), 500) or rev.moderation_reason
    log_audit("review_moderated", "review", rev.id, actor_id=g.current_user.id, actor_role="admin", new_value={"status": rev.status}, reason=rev.moderation_reason)
    db.session.commit()
    return success_response(rev.to_dict(), message="Review moderation updated.")


@admin_bp.get("/complaints")
@admin_required
def admin_complaints():
    comps = Complaint.query.order_by(Complaint.created_at.desc()).all()
    return success_response([c.to_dict(include_internal=True) for c in comps])


@admin_bp.patch("/complaints/<comp_id>")
@admin_required
def admin_update_complaint(comp_id: str):
    comp = db.session.get(Complaint, comp_id)
    if not comp:
        raise APIError("Complaint not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    if "status" in data:
        validate_transition("complaint", comp.status, data["status"])
        comp.status = data["status"]
        if data["status"] in ("resolved", "closed"):
            comp.resolved_at = _utcnow()
    if "priority" in data and data["priority"] in ("low", "medium", "high", "critical"):
        comp.priority = data["priority"]
    if "admin_response" in data:
        comp.admin_response = sanitize_text(data["admin_response"], 2000)
    if "internal_notes" in data:
        comp.internal_notes = sanitize_text(data["internal_notes"], 2000)
    comp.assigned_admin_id = g.current_user.id
    create_notification(comp.user_id, "complaint_updated", f"Complaint {comp.ticket_number} updated", f"Status: {comp.status}. {comp.admin_response or ''}"[:160], link="/buyer/complaints")
    log_audit("complaint_updated", "complaint", comp.id, actor_id=g.current_user.id, actor_role="admin", new_value={"status": comp.status})
    db.session.commit()
    return success_response(comp.to_dict(include_internal=True), message="Complaint updated.")


@admin_bp.get("/fraud-reports")
@admin_required
def admin_fraud_reports():
    reps = FraudReport.query.order_by(FraudReport.created_at.desc()).all()
    listing_reps = ListingReport.query.order_by(ListingReport.created_at.desc()).all()
    return success_response({
        "fraud_reports": [r.to_dict() for r in reps],
        "listing_reports": [r.to_dict() for r in listing_reps],
    })


@admin_bp.patch("/fraud-reports/<report_id>")
@admin_required
def admin_update_fraud_report(report_id: str):
    rep = db.session.get(FraudReport, report_id)
    if not rep:
        raise APIError("Report not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    if data.get("status") in ("open", "investigating", "escalated", "resolved", "dismissed"):
        rep.status = data["status"]
        if rep.status in ("resolved", "dismissed"):
            rep.resolved_at = _utcnow()
            rep.resolved_by_id = g.current_user.id
    if "findings" in data:
        rep.findings = sanitize_text(data["findings"], 2000)
    log_audit("fraud_report_updated", "fraud_report", rep.id, actor_id=g.current_user.id, actor_role="admin", new_value={"status": rep.status})
    db.session.commit()
    return success_response(rep.to_dict(), message="Fraud report updated.")


@admin_bp.get("/announcements")
@admin_required
def admin_list_announcements():
    items = Announcement.query.order_by(Announcement.created_at.desc()).all()
    return success_response([a.to_dict() for a in items])


@admin_bp.post("/announcements")
@admin_required
def admin_create_announcement():
    data = request.get_json(silent=True) or {}
    title = sanitize_text(data.get("title"), 180)
    message = sanitize_text(data.get("message"), 2000)
    target_role = data.get("target_role", "all")
    if not title or not message:
        raise APIError("Title and message are required.", 400, "VALIDATION_ERROR")

    users = User.query.filter_by(status="active").filter(User.deleted_at.is_(None)).all()
    targets = users if target_role == "all" else [u for u in users if target_role in u.role_names]
    for u in targets:
        create_notification(u.id, "announcement", title, message)

    ann = Announcement(
        title=title,
        message=message,
        target_role=target_role,
        announcement_type=sanitize_text(data.get("announcement_type", "general"), 40),
        created_by_id=g.current_user.id,
        sent_count=len(targets),
    )
    db.session.add(ann)
    log_audit("announcement_sent", "announcement", ann.id, actor_id=g.current_user.id, actor_role="admin", new_value={"title": title, "target": target_role, "sent": len(targets)})
    db.session.commit()
    return success_response(ann.to_dict(), message=f"Announcement sent to {len(targets)} user(s).", status_code=201)


# ------------------------------------------------------------------
# CSV Reports, Settings, Audit Logs
# ------------------------------------------------------------------

@admin_bp.get("/reports")
@admin_required
def admin_export_report():
    report_type = request.args.get("type", "orders")
    if report_type == "users":
        rows = [[u.id, u.full_name, u.mobile, u.email, ",".join(u.role_names), u.status, u.created_at] for u in User.query.all()]
        return csv_response("farmconnect_users.csv", ["ID", "Name", "Mobile", "Email", "Roles", "Status", "Created At"], rows)
    if report_type == "listings":
        rows = [[l.id, l.title, l.breed, l.category.name if l.category else "", l.price, l.state, l.district, l.status] for l in Listing.query.all()]
        return csv_response("farmconnect_listings.csv", ["ID", "Title", "Breed", "Category", "Price INR", "State", "District", "Status"], rows)
    if report_type == "commissions":
        rows = [[c.order_id, c.eligible_sale_amount, c.commission_rate, c.gross_commission, c.refunded_commission, c.net_commission, c.seller_allocation, c.status] for c in Commission.query.all()]
        return csv_response("farmconnect_commissions.csv", ["Order ID", "Eligible Sale INR", "Rate", "Gross Commission", "Refunded", "Net Commission", "Seller Allocation", "Status"], rows)
    if report_type == "settlements":
        rows = [[s.id, s.order_id, s.seller_id, s.gross_seller_share, s.adjustments, s.net_payable, s.status, s.settled_at] for s in Settlement.query.all()]
        return csv_response("farmconnect_settlements.csv", ["ID", "Order ID", "Seller ID", "Gross Share", "Adjustments", "Net Payable", "Status", "Settled At"], rows)
    if report_type == "complaints":
        rows = [[c.ticket_number, c.category, c.subject, c.priority, c.status, c.created_at] for c in Complaint.query.all()]
        return csv_response("farmconnect_complaints.csv", ["Ticket", "Category", "Subject", "Priority", "Status", "Created At"], rows)

    rows = [[o.order_number, o.buyer_id, o.seller_id, o.eligible_amount, o.delivery_fee, o.total_amount, o.commission_amount, o.seller_allocation, o.payment_status, o.status, o.created_at] for o in Order.query.all()]
    return csv_response("farmconnect_orders.csv", ["Order Number", "Buyer ID", "Seller ID", "Animal Price INR", "Delivery INR", "Total INR", "Commission INR", "Seller Share INR", "Payment Status", "Order Status", "Created At"], rows)


@admin_bp.get("/settings")
@admin_required
def admin_get_settings():
    settings = PlatformSetting.query.order_by(PlatformSetting.key.asc()).all()
    return success_response([s.to_dict() for s in settings])


@admin_bp.patch("/settings")
@admin_required
def admin_update_settings():
    data = request.get_json(silent=True) or {}
    updates = data.get("settings") if isinstance(data.get("settings"), dict) else data
    changed = []
    for k, v in updates.items():
        if k in ("SECRET_KEY", "JWT_SECRET_KEY", "PAYMENT_CLIENT_SECRET"):
            continue
        setting = PlatformSetting.query.filter_by(key=k).first()
        old_val = setting.value if setting else None
        if setting:
            setting.value = str(v)
            setting.updated_by_id = g.current_user.id
        else:
            setting = PlatformSetting(key=k, value=str(v), updated_by_id=g.current_user.id)
            db.session.add(setting)
        log_audit("setting_updated", "platform_setting", k, actor_id=g.current_user.id, actor_role="admin", previous_value={"value": old_val}, new_value={"value": str(v)})
        changed.append(k)
    db.session.commit()
    return success_response({"updated_keys": changed}, message="Platform settings updated.")


@admin_bp.get("/audit-logs")
@admin_required
def admin_audit_logs():
    query = AuditLog.query.order_by(AuditLog.created_at.desc())
    items, meta = paginate_query(query, default_per_page=50)
    return success_response([a.to_dict() for a in items], metadata=meta)
