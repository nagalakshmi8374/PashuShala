from datetime import datetime
from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, iso


class Review(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("order_id", "reviewer_id", "direction", name="uq_review_order_reviewer_dir"),
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_review_rating_range"),
    )

    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False, index=True)
    listing_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("listings.id", ondelete="SET NULL"), index=True)
    reviewer_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    target_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    direction: Mapped[str] = mapped_column(String(30), default="buyer_to_seller", nullable=False)  # buyer_to_seller, seller_to_buyer

    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    communication_rating: Mapped[int | None] = mapped_column(Integer)
    accuracy_rating: Mapped[int | None] = mapped_column(Integer)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="approved", nullable=False, index=True)  # approved, hidden, pending, flagged
    moderation_reason: Mapped[str | None] = mapped_column(Text)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    order = relationship("Order")
    listing = relationship("Listing")
    reviewer = relationship("User", foreign_keys=[reviewer_id])
    target_user = relationship("User", foreign_keys=[target_user_id])
    responses = relationship("ReviewResponse", back_populates="review", cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_id": self.order_id,
            "order_number": self.order.order_number if self.order else None,
            "listing_id": self.listing_id,
            "listing_title": self.listing.title if self.listing else None,
            "reviewer_id": self.reviewer_id,
            "reviewer_name": self.reviewer.full_name if self.reviewer else None,
            "target_user_id": self.target_user_id,
            "target_user_name": self.target_user.full_name if self.target_user else None,
            "direction": self.direction,
            "rating": self.rating,
            "communication_rating": self.communication_rating,
            "accuracy_rating": self.accuracy_rating,
            "comment": self.comment,
            "status": self.status,
            "moderation_reason": self.moderation_reason,
            "is_demo_data": self.is_demo_data,
            "responses": [r.to_dict() for r in self.responses],
            "created_at": iso(self.created_at),
            "updated_at": iso(self.updated_at),
        }


class ReviewResponse(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "review_responses"

    review_id: Mapped[str] = mapped_column(String(36), ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False, index=True)
    responder_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    review = relationship("Review", back_populates="responses")
    responder = relationship("User")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "responder_id": self.responder_id,
            "responder_name": self.responder.full_name if self.responder else None,
            "body": self.body,
            "created_at": iso(self.created_at),
        }


class ReviewReport(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "review_reports"

    review_id: Mapped[str] = mapped_column(String(36), ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False, index=True)
    reporter_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="open", nullable=False)


class Complaint(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "complaints"

    ticket_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    order_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("orders.id", ondelete="SET NULL"), index=True)
    listing_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("listings.id", ondelete="SET NULL"), index=True)
    against_user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))

    category: Mapped[str] = mapped_column(String(60), nullable=False)  # incorrect_listing, seller_behavior, payment, delivery, cancellation, animal_condition, fraud, animal_welfare, other
    subject: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)  # low, medium, high, critical
    status: Mapped[str] = mapped_column(String(30), default="open", nullable=False, index=True)  # open, under_review, awaiting_response, escalated, resolved, closed, reopened
    admin_response: Mapped[str | None] = mapped_column(Text)
    internal_notes: Mapped[str | None] = mapped_column(Text)
    assigned_admin_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user = relationship("User", foreign_keys=[user_id])
    messages = relationship("ComplaintMessage", back_populates="complaint", cascade="all, delete-orphan", order_by="ComplaintMessage.created_at.asc()")
    attachments = relationship("ComplaintAttachment", back_populates="complaint", cascade="all, delete-orphan")

    def to_dict(self, include_internal: bool = False) -> dict:
        data = {
            "id": self.id,
            "ticket_number": self.ticket_number,
            "user_id": self.user_id,
            "user_name": self.user.full_name if self.user else None,
            "order_id": self.order_id,
            "listing_id": self.listing_id,
            "category": self.category,
            "subject": self.subject,
            "description": self.description,
            "priority": self.priority,
            "status": self.status,
            "admin_response": self.admin_response,
            "resolved_at": iso(self.resolved_at),
            "messages": [m.to_dict() for m in self.messages],
            "attachments": [{"id": a.id, "url": a.url, "file_name": a.file_name} for a in self.attachments],
            "created_at": iso(self.created_at),
            "updated_at": iso(self.updated_at),
        }
        if include_internal:
            data["internal_notes"] = self.internal_notes
            data["assigned_admin_id"] = self.assigned_admin_id
        return data


class ComplaintMessage(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "complaint_messages"

    complaint_id: Mapped[str] = mapped_column(String(36), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True)
    sender_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    complaint = relationship("Complaint", back_populates="messages")
    sender = relationship("User")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "sender_id": self.sender_id,
            "sender_name": self.sender.full_name if self.sender else None,
            "is_admin": self.is_admin,
            "body": self.body,
            "created_at": iso(self.created_at),
        }


class ComplaintAttachment(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "complaint_attachments"

    complaint_id: Mapped[str] = mapped_column(String(36), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    file_name: Mapped[str | None] = mapped_column(String(180))

    complaint = relationship("Complaint", back_populates="attachments")


class SupportTicket(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "support_tickets"

    ticket_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    subject: Mapped[str] = mapped_column(String(180), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="open", nullable=False)
