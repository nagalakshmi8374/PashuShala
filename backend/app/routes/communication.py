from datetime import datetime, timezone
from flask import Blueprint, g, request
from sqlalchemy import desc
from app.extensions import db
from app.models import (
    Conversation,
    ConversationParticipant,
    Listing,
    Message,
    MessageReport,
    Notification,
    NotificationPreference,
    User,
)
from app.utils.auth import auth_required
from app.utils.notifications import create_notification
from app.utils.pagination import paginate_query
from app.utils.responses import APIError, success_response
from app.utils.security import sanitize_text

comm_bp = Blueprint("communication", __name__, url_prefix="/api/v1")


def _utcnow():
    return datetime.now(timezone.utc)


def _ensure_participant(conv_id: str, user_id: str) -> ConversationParticipant:
    p = ConversationParticipant.query.filter_by(conversation_id=conv_id, user_id=user_id).first()
    if not p:
        raise APIError("You do not have access to this conversation.", 403, "FORBIDDEN")
    return p


@comm_bp.get("/conversations")
@auth_required
def list_conversations():
    uid = g.current_user.id
    part_conv_ids = [p.conversation_id for p in ConversationParticipant.query.filter_by(user_id=uid).all()]
    if not part_conv_ids:
        return success_response([])
    convs = (
        Conversation.query.filter(Conversation.id.in_(part_conv_ids))
        .order_by(desc(Conversation.last_message_at), desc(Conversation.updated_at))
        .all()
    )
    return success_response([c.to_dict(current_user_id=uid) for c in convs])


@comm_bp.post("/conversations")
@auth_required
def create_or_get_conversation():
    data = request.get_json(silent=True) or {}
    uid = g.current_user.id
    recipient_id = data.get("recipient_id")
    listing_id = data.get("listing_id")
    order_id = data.get("order_id")
    conv_type = data.get("conversation_type", "marketplace")

    if listing_id and not recipient_id:
        lst = db.session.get(Listing, listing_id)
        if lst:
            recipient_id = lst.seller_id

    if not recipient_id:
        # Support conversation routes to an admin
        admin_user = User.query.join(User.user_roles).join(Conversation.participants, isouter=True).first()
        from app.models import Role, UserRole
        admin_role = Role.query.filter_by(name="admin").first()
        if admin_role:
            ur = UserRole.query.filter_by(role_id=admin_role.id).first()
            recipient_id = ur.user_id if ur else None

    if not recipient_id or recipient_id == uid:
        raise APIError("Select a valid recipient to start a conversation.", 400, "INVALID_RECIPIENT")

    recipient = db.session.get(User, recipient_id)
    if not recipient:
        raise APIError("Recipient not found.", 404, "NOT_FOUND")

    # Reuse existing conversation for the same pair + listing
    my_conv_ids = {p.conversation_id for p in ConversationParticipant.query.filter_by(user_id=uid).all()}
    other_conv_ids = {p.conversation_id for p in ConversationParticipant.query.filter_by(user_id=recipient_id).all()}
    common_ids = my_conv_ids.intersection(other_conv_ids)
    existing = None
    if common_ids:
        q = Conversation.query.filter(Conversation.id.in_(common_ids))
        if listing_id:
            existing = q.filter(Conversation.listing_id == listing_id).first()
        else:
            existing = q.order_by(desc(Conversation.updated_at)).first()

    if existing:
        if data.get("initial_message"):
            body = sanitize_text(data["initial_message"], 2000)
            if body:
                db.session.add(Message(conversation_id=existing.id, sender_id=uid, body=body))
                existing.last_message_at = _utcnow()
                db.session.commit()
        return success_response(existing.to_dict(current_user_id=uid), message="Conversation ready.")

    conv = Conversation(
        subject=sanitize_text(data.get("subject"), 180) or None,
        listing_id=listing_id,
        order_id=order_id,
        conversation_type=conv_type,
        last_message_at=_utcnow(),
    )
    db.session.add(conv)
    db.session.flush()
    db.session.add(ConversationParticipant(conversation_id=conv.id, user_id=uid, last_read_at=_utcnow()))
    db.session.add(ConversationParticipant(conversation_id=conv.id, user_id=recipient_id))

    initial_msg = sanitize_text(data.get("initial_message"), 2000)
    if initial_msg:
        db.session.add(Message(conversation_id=conv.id, sender_id=uid, body=initial_msg))
        create_notification(
            recipient_id, "new_message", f"New message from {g.current_user.full_name}",
            initial_msg[:120], link=f"/buyer/messages/{conv.id}" if recipient.has_role("buyer") else f"/seller/messages/{conv.id}"
        )

    db.session.commit()
    return success_response(conv.to_dict(current_user_id=uid), message="Conversation started.", status_code=201)


@comm_bp.get("/conversations/<conv_id>/messages")
@auth_required
def list_messages(conv_id: str):
    uid = g.current_user.id
    part = _ensure_participant(conv_id, uid)
    conv = db.session.get(Conversation, conv_id)
    part.last_read_at = _utcnow()
    db.session.commit()
    return success_response({
        "conversation": conv.to_dict(current_user_id=uid),
        "messages": [m.to_dict() for m in conv.messages],
    })


@comm_bp.post("/conversations/<conv_id>/messages")
@auth_required
def send_message(conv_id: str):
    uid = g.current_user.id
    part = _ensure_participant(conv_id, uid)
    if part.is_blocked:
        raise APIError("This conversation is blocked.", 403, "CONVERSATION_BLOCKED")
    conv = db.session.get(Conversation, conv_id)
    data = request.get_json(silent=True) or {}
    body = sanitize_text(data.get("body"), 2000)
    if not body:
        raise APIError("Message text cannot be empty.", 400, "VALIDATION_ERROR")

    msg = Message(conversation_id=conv.id, sender_id=uid, body=body)
    db.session.add(msg)
    conv.last_message_at = _utcnow()
    part.last_read_at = _utcnow()

    for other in conv.participants:
        if other.user_id != uid and not other.is_blocked:
            target_link = f"/seller/messages/{conv.id}" if (other.user and other.user.has_role("seller") and not other.user.has_role("buyer")) else f"/buyer/messages/{conv.id}"
            create_notification(
                other.user_id,
                "new_message",
                f"New message from {g.current_user.full_name}",
                body[:120],
                link=target_link,
            )

    db.session.commit()
    return success_response(msg.to_dict(), message="Message sent.", status_code=201)


@comm_bp.post("/conversations/<conv_id>/block")
@auth_required
def toggle_block_conversation(conv_id: str):
    part = _ensure_participant(conv_id, g.current_user.id)
    part.is_blocked = not part.is_blocked
    db.session.commit()
    return success_response({"is_blocked": part.is_blocked}, message="Conversation updated.")


@comm_bp.post("/messages/<msg_id>/report")
@auth_required
def report_message(msg_id: str):
    msg = db.session.get(Message, msg_id)
    if not msg:
        raise APIError("Message not found.", 404, "NOT_FOUND")
    _ensure_participant(msg.conversation_id, g.current_user.id)
    data = request.get_json(silent=True) or {}
    reason = sanitize_text(data.get("reason", "Inappropriate message"), 1000)
    msg.is_reported = True
    db.session.add(MessageReport(message_id=msg.id, reporter_id=g.current_user.id, reason=reason))
    db.session.commit()
    return success_response(None, message="Message reported for moderation.", status_code=201)


# ------------------------------------------------------------------
# Notifications
# ------------------------------------------------------------------

@comm_bp.get("/notifications")
@auth_required
def list_notifications():
    uid = g.current_user.id
    unread_only = request.args.get("unread_only") == "true"
    query = Notification.query.filter_by(user_id=uid)
    if unread_only:
        query = query.filter_by(is_read=False)
    query = query.order_by(Notification.created_at.desc())
    items, meta = paginate_query(query, default_per_page=25)
    meta["unread_count"] = Notification.query.filter_by(user_id=uid, is_read=False).count()
    return success_response([n.to_dict() for n in items], metadata=meta)


@comm_bp.patch("/notifications/<notif_id>/read")
@auth_required
def mark_notification_read(notif_id: str):
    n = Notification.query.filter_by(id=notif_id, user_id=g.current_user.id).first()
    if not n:
        raise APIError("Notification not found.", 404, "NOT_FOUND")
    n.is_read = True
    n.read_at = _utcnow()
    db.session.commit()
    return success_response(n.to_dict(), message="Marked as read.")


@comm_bp.post("/notifications/read-all")
@auth_required
def mark_all_read():
    Notification.query.filter_by(user_id=g.current_user.id, is_read=False).update({"is_read": True, "read_at": _utcnow()})
    db.session.commit()
    return success_response(None, message="All notifications marked as read.")


@comm_bp.get("/notification-preferences")
@auth_required
def get_notification_preferences():
    pref = NotificationPreference.query.filter_by(user_id=g.current_user.id).first()
    if not pref:
        pref = NotificationPreference(user_id=g.current_user.id)
        db.session.add(pref)
        db.session.commit()
    return success_response(pref.to_dict())


@comm_bp.patch("/notification-preferences")
@auth_required
def update_notification_preferences():
    pref = NotificationPreference.query.filter_by(user_id=g.current_user.id).first()
    if not pref:
        pref = NotificationPreference(user_id=g.current_user.id)
        db.session.add(pref)
    data = request.get_json(silent=True) or {}
    for k in ("in_app_enabled", "email_enabled", "sms_enabled", "marketing_enabled"):
        if k in data:
            setattr(pref, k, bool(data[k]))
    db.session.commit()
    return success_response(pref.to_dict(), message="Notification preferences updated.")
