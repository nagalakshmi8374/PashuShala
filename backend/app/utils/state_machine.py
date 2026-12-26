"""Centralized state transition validators for all FarmConnect domain entities."""

from app.utils.responses import APIError

LISTING_TRANSITIONS = {
    "draft": {"submitted", "removed"},
    "submitted": {"under_review", "approved", "rejected", "changes_requested", "removed"},
    "under_review": {"approved", "rejected", "changes_requested", "removed"},
    "changes_requested": {"submitted", "draft", "removed"},
    "rejected": {"submitted", "draft", "removed"},
    "approved": {"active", "paused", "removed"},
    "active": {"paused", "reserved", "sold", "expired", "removed", "under_review", "changes_requested"},
    "paused": {"active", "removed", "submitted"},
    "reserved": {"active", "sold", "removed"},
    "sold": {"removed"},
    "expired": {"submitted", "removed", "draft"},
    "removed": set(),
}

PURCHASE_REQUEST_TRANSITIONS = {
    "pending": {"accepted", "rejected", "counter_offered", "expired", "cancelled"},
    "counter_offered": {"accepted", "rejected", "counter_offered", "expired", "cancelled"},
    "accepted": {"converted_to_order", "cancelled", "expired"},
    "rejected": set(),
    "expired": set(),
    "cancelled": set(),
    "converted_to_order": set(),
}

ORDER_TRANSITIONS = {
    "created": {"awaiting_payment", "cancelled"},
    "awaiting_payment": {"paid", "payment_failed", "cancelled"},
    "payment_failed": {"awaiting_payment", "cancelled"},
    "paid": {"confirmed", "ready_for_fulfillment", "fulfilled", "cancellation_requested", "disputed", "refund_pending", "refunded"},
    "confirmed": {"ready_for_fulfillment", "fulfilled", "completed", "cancellation_requested", "disputed", "refund_pending"},
    "ready_for_fulfillment": {"fulfilled", "completed", "cancellation_requested", "disputed", "refund_pending"},
    "fulfilled": {"completed", "disputed", "refund_pending"},
    "completed": {"disputed"},
    "cancellation_requested": {"cancelled", "refund_pending", "confirmed", "paid", "disputed"},
    "disputed": {"refund_pending", "completed", "cancelled", "resolved"},
    "refund_pending": {"refunded", "paid", "disputed"},
    "refunded": set(),
    "cancelled": set(),
}

INVENTORY_TRANSITIONS = {
    "available": {"reserved", "unavailable"},
    "reserved": {"sold", "available"},
    "unavailable": {"available"},
    "sold": set(),
}

AD_TRANSITIONS = {
    "draft": {"pending", "submitted", "cancelled"},
    "pending": {"under_review", "approved", "rejected", "awaiting_payment", "cancelled"},
    "awaiting_payment": {"under_review", "approved", "cancelled"},
    "submitted": {"under_review", "approved", "rejected", "cancelled"},
    "under_review": {"approved", "rejected", "cancelled"},
    "approved": {"scheduled", "active", "paused", "rejected", "removed", "expired"},
    "scheduled": {"active", "paused", "removed", "cancelled", "expired"},
    "active": {"paused", "expired", "removed"},
    "paused": {"active", "expired", "removed"},
    "rejected": set(),
    "expired": {"pending", "submitted"},
    "removed": set(),
    "cancelled": set(),
}

REFUND_TRANSITIONS = {
    "requested": {"under_review", "approved", "processing", "rejected"},
    "under_review": {"approved", "processing", "rejected"},
    "approved": {"processing", "completed", "failed"},
    "processing": {"completed", "failed"},
    "failed": {"processing", "rejected"},
    "completed": set(),
    "rejected": set(),
}

COMPLAINT_TRANSITIONS = {
    "open": {"under_review", "awaiting_response", "escalated", "resolved", "closed"},
    "under_review": {"awaiting_response", "escalated", "resolved", "closed"},
    "awaiting_response": {"under_review", "escalated", "resolved", "closed"},
    "escalated": {"under_review", "resolved", "closed"},
    "resolved": {"closed", "reopened"},
    "reopened": {"under_review", "escalated", "resolved", "closed"},
    "closed": {"reopened"},
}

TRANSITION_MAPS = {
    "listing": LISTING_TRANSITIONS,
    "purchase_request": PURCHASE_REQUEST_TRANSITIONS,
    "order": ORDER_TRANSITIONS,
    "inventory": INVENTORY_TRANSITIONS,
    "advertisement": AD_TRANSITIONS,
    "refund": REFUND_TRANSITIONS,
    "complaint": COMPLAINT_TRANSITIONS,
}


def validate_transition(entity: str, current_status: str, target_status: str) -> None:
    if current_status == target_status:
        return
    mapping = TRANSITION_MAPS.get(entity)
    if not mapping:
        raise ValueError(f"Unknown state machine entity: {entity}")
    allowed = mapping.get(current_status, set())
    if target_status not in allowed:
        raise APIError(
            f"Cannot transition {entity.replace('_', ' ')} from '{current_status}' to '{target_status}'.",
            status_code=409,
            error_code="INVALID_STATE_TRANSITION",
        )
