import uuid
from datetime import datetime, timedelta, timezone
from flask import Blueprint, g, request
from app.extensions import db
from app.models import Complaint, ComplaintMessage, Order, Review, ReviewReport, ReviewResponse
from app.utils.auth import auth_required
from app.utils.notifications import create_notification
from app.utils.responses import APIError, success_response
from app.utils.security import sanitize_text

feedback_bp = Blueprint("feedback", __name__, url_prefix="/api/v1")


def _utcnow():
    return datetime.now(timezone.utc)


@feedback_bp.get("/reviews")
def list_public_reviews():
    target_user_id = request.args.get("target_user_id")
    listing_id = request.args.get("listing_id")
    query = Review.query.filter_by(status="approved")
    if target_user_id:
        query = query.filter_by(target_user_id=target_user_id)
    if listing_id:
        query = query.filter_by(listing_id=listing_id)
    reviews = query.order_by(Review.created_at.desc()).limit(50).all()
    return success_response([r.to_dict() for r in reviews])


@feedback_bp.get("/reviews/mine")
@auth_required
def list_my_reviews():
    uid = g.current_user.id
    written = Review.query.filter_by(reviewer_id=uid).order_by(Review.created_at.desc()).all()
    received = Review.query.filter_by(target_user_id=uid).order_by(Review.created_at.desc()).all()
    return success_response({
        "written": [r.to_dict() for r in written],
        "received": [r.to_dict() for r in received],
    })


@feedback_bp.post("/reviews")
@auth_required
def create_review():
    data = request.get_json(silent=True) or {}
    order_id = data.get("order_id")
    order = db.session.get(Order, order_id)
    if not order:
        raise APIError("Order not found.", 404, "NOT_FOUND")
    if order.status not in ("completed", "fulfilled"):
        raise APIError("Reviews can only be submitted for eligible completed orders.", 409, "ORDER_NOT_ELIGIBLE")

    uid = g.current_user.id
    if uid == order.buyer_id:
        direction = "buyer_to_seller"
        target_user_id = order.seller_id
    elif uid == order.seller_id:
        direction = "seller_to_buyer"
        target_user_id = order.buyer_id
    else:
        raise APIError("Only participants in this order can leave a review.", 403, "FORBIDDEN")

    existing = Review.query.filter_by(order_id=order.id, reviewer_id=uid, direction=direction).first()
    if existing:
        raise APIError("You have already submitted a review for this order.", 409, "DUPLICATE_REVIEW")

    rating = int(data.get("rating", 0))
    if rating < 1 or rating > 5:
        raise APIError("Rating must be between 1 and 5 stars.", 400, "VALIDATION_ERROR")
    comment = sanitize_text(data.get("comment"), 1500)
    if len(comment) < 5:
        raise APIError("Please write a short comment (at least 5 characters).", 400, "VALIDATION_ERROR")

    first_item = order.items[0] if order.items else None
    rev = Review(
        order_id=order.id,
        listing_id=first_item.listing_id if first_item else None,
        reviewer_id=uid,
        target_user_id=target_user_id,
        direction=direction,
        rating=rating,
        communication_rating=int(data["communication_rating"]) if data.get("communication_rating") else None,
        accuracy_rating=int(data["accuracy_rating"]) if data.get("accuracy_rating") else None,
        comment=comment,
        status="approved",
    )
    db.session.add(rev)
    create_notification(
        target_user_id, "review_received", "New review received",
        f"{g.current_user.full_name} left you a {rating}-star review.",
        link="/seller/reviews" if direction == "buyer_to_seller" else "/buyer/reviews",
    )
    db.session.commit()
    return success_response(rev.to_dict(), message="Thank you for your review!", status_code=201)


@feedback_bp.patch("/reviews/<review_id>")
@auth_required
def update_review(review_id: str):
    rev = db.session.get(Review, review_id)
    if not rev:
        raise APIError("Review not found.", 404, "NOT_FOUND")
    if rev.reviewer_id != g.current_user.id:
        raise APIError("Forbidden.", 403, "FORBIDDEN")
    created = rev.created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    if _utcnow() - created > timedelta(days=7):
        raise APIError("Reviews can only be edited within 7 days of posting.", 409, "EDIT_WINDOW_EXPIRED")

    data = request.get_json(silent=True) or {}
    if "rating" in data:
        rev.rating = max(1, min(5, int(data["rating"])))
    if "comment" in data:
        rev.comment = sanitize_text(data["comment"], 1500)
    db.session.commit()
    return success_response(rev.to_dict(), message="Review updated.")


@feedback_bp.post("/reviews/<review_id>/respond")
@auth_required
def respond_to_review(review_id: str):
    rev = db.session.get(Review, review_id)
    if not rev:
        raise APIError("Review not found.", 404, "NOT_FOUND")
    if rev.target_user_id != g.current_user.id:
        raise APIError("Only the reviewed user can post a response.", 403, "FORBIDDEN")
    data = request.get_json(silent=True) or {}
    body = sanitize_text(data.get("body"), 1000)
    if not body:
        raise APIError("Response text is required.", 400, "VALIDATION_ERROR")
    resp = ReviewResponse(review_id=rev.id, responder_id=g.current_user.id, body=body)
    db.session.add(resp)
    db.session.commit()
    return success_response(resp.to_dict(), message="Response posted.", status_code=201)


@feedback_bp.post("/reviews/<review_id>/report")
@auth_required
def report_review(review_id: str):
    rev = db.session.get(Review, review_id)
    if not rev:
        raise APIError("Review not found.", 404, "NOT_FOUND")
    data = request.get_json(silent=True) or {}
    db.session.add(ReviewReport(review_id=rev.id, reporter_id=g.current_user.id, reason=sanitize_text(data.get("reason", "Inappropriate content"), 1000)))
    rev.status = "flagged"
    db.session.commit()
    return success_response(None, message="Review reported for moderation.", status_code=201)


# ------------------------------------------------------------------
# Complaints
# ------------------------------------------------------------------

@feedback_bp.get("/complaints")
@auth_required
def list_my_complaints():
    comps = Complaint.query.filter_by(user_id=g.current_user.id).order_by(Complaint.created_at.desc()).all()
    return success_response([c.to_dict() for c in comps])


@feedback_bp.get("/complaints/<comp_id>")
@auth_required
def get_complaint(comp_id: str):
    comp = db.session.get(Complaint, comp_id)
    if not comp:
        raise APIError("Complaint not found.", 404, "NOT_FOUND")
    user = g.current_user
    if comp.user_id != user.id and not (user.has_role("admin") or user.has_role("super_admin")):
        raise APIError("Forbidden.", 403, "FORBIDDEN")
    return success_response(comp.to_dict(include_internal=user.has_role("admin") or user.has_role("super_admin")))


@feedback_bp.post("/complaints")
@auth_required
def create_complaint():
    data = request.get_json(silent=True) or {}
    subject = sanitize_text(data.get("subject"), 180)
    description = sanitize_text(data.get("description"), 3000)
    category = sanitize_text(data.get("category", "other"), 60)
    if len(subject) < 4 or len(description) < 10:
        raise APIError("Subject and detailed description (min 10 chars) are required.", 400, "VALIDATION_ERROR")

    ticket_num = f"CMP-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"
    comp = Complaint(
        ticket_number=ticket_num,
        user_id=g.current_user.id,
        order_id=data.get("order_id") or None,
        listing_id=data.get("listing_id") or None,
        category=category,
        subject=subject,
        description=description,
        priority="high" if category in ("fraud", "animal_welfare", "payment") else "medium",
        status="open",
    )
    db.session.add(comp)
    db.session.flush()
    create_notification(
        g.current_user.id, "complaint_updated", f"Complaint submitted ({ticket_num})",
        f"Your complaint '{subject}' has been registered and assigned for review.",
        link="/buyer/complaints",
    )
    db.session.commit()
    return success_response(comp.to_dict(), message=f"Complaint submitted with ticket {ticket_num}.", status_code=201)


@feedback_bp.post("/complaints/<comp_id>/messages")
@auth_required
def add_complaint_message(comp_id: str):
    comp = db.session.get(Complaint, comp_id)
    if not comp:
        raise APIError("Complaint not found.", 404, "NOT_FOUND")
    user = g.current_user
    is_admin = user.has_role("admin") or user.has_role("super_admin")
    if comp.user_id != user.id and not is_admin:
        raise APIError("Forbidden.", 403, "FORBIDDEN")
    data = request.get_json(silent=True) or {}
    body = sanitize_text(data.get("body"), 2000)
    if not body:
        raise APIError("Message body is required.", 400, "VALIDATION_ERROR")

    msg = ComplaintMessage(complaint_id=comp.id, sender_id=user.id, is_admin=is_admin, body=body)
    db.session.add(msg)
    if is_admin:
        comp.admin_response = body
        create_notification(comp.user_id, "complaint_updated", f"Admin replied to {comp.ticket_number}", body[:140], link="/buyer/complaints")
    db.session.commit()
    return success_response(msg.to_dict(), message="Message added.", status_code=201)
