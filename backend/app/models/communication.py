from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, iso


class Conversation(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "conversations"

    subject: Mapped[str | None] = mapped_column(String(180))
    listing_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("listings.id", ondelete="SET NULL"), index=True)
    order_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("orders.id", ondelete="SET NULL"), index=True)
    conversation_type: Mapped[str] = mapped_column(String(30), default="marketplace", nullable=False)  # marketplace, support
    last_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    participants = relationship("ConversationParticipant", back_populates="conversation", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at.asc()")
    listing = relationship("Listing")

    def to_dict(self, current_user_id: str | None = None) -> dict:
        unread_count = 0
        other_participants = []
        is_blocked = False
        for p in self.participants:
            if p.user_id == current_user_id:
                is_blocked = p.is_blocked
                last_read = p.last_read_at
                unread_count = sum(
                    1 for m in self.messages
                    if m.sender_id != current_user_id and (last_read is None or m.created_at > last_read)
                )
            elif p.user:
                other_participants.append({
                    "id": p.user.id,
                    "full_name": p.user.full_name,
                    "farm_name": p.user.profile.farm_name if p.user.profile else None,
                    "roles": p.user.role_names,
                })
        last_msg = self.messages[-1] if self.messages else None
        return {
            "id": self.id,
            "subject": self.subject,
            "listing_id": self.listing_id,
            "listing_title": self.listing.title if self.listing else None,
            "order_id": self.order_id,
            "conversation_type": self.conversation_type,
            "participants": other_participants,
            "unread_count": unread_count,
            "is_blocked": is_blocked,
            "last_message": last_msg.to_dict() if last_msg else None,
            "last_message_at": iso(self.last_message_at or self.updated_at),
            "created_at": iso(self.created_at),
        }


class ConversationParticipant(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "conversation_participants"
    __table_args__ = (UniqueConstraint("conversation_id", "user_id", name="uq_conv_participant"),)

    conversation_id: Mapped[str] = mapped_column(String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    last_read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    conversation = relationship("Conversation", back_populates="participants")
    user = relationship("User")


class Message(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "messages"

    conversation_id: Mapped[str] = mapped_column(String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    sender_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    is_reported: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    conversation = relationship("Conversation", back_populates="messages")
    sender = relationship("User")
    attachments = relationship("MessageAttachment", back_populates="message", cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "sender_id": self.sender_id,
            "sender_name": self.sender.full_name if self.sender else None,
            "body": self.body,
            "is_reported": self.is_reported,
            "attachments": [{"id": a.id, "url": a.url, "file_name": a.file_name} for a in self.attachments],
            "created_at": iso(self.created_at),
        }


class MessageAttachment(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "message_attachments"

    message_id: Mapped[str] = mapped_column(String(36), ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, index=True)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    file_name: Mapped[str | None] = mapped_column(String(180))

    message = relationship("Message", back_populates="attachments")


class MessageReport(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "message_reports"

    message_id: Mapped[str] = mapped_column(String(36), ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, index=True)
    reporter_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="open", nullable=False)


class Notification(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "notifications"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    link: Mapped[str | None] = mapped_column(String(255))
    meta: Mapped[dict | None] = mapped_column(JSON, default=dict)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "title": self.title,
            "message": self.message,
            "link": self.link,
            "metadata": self.meta or {},
            "is_read": self.is_read,
            "read_at": iso(self.read_at),
            "created_at": iso(self.created_at),
        }


class NotificationPreference(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "notification_preferences"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    in_app_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    email_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sms_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    marketing_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    def to_dict(self) -> dict:
        return {
            "in_app_enabled": self.in_app_enabled,
            "email_enabled": self.email_enabled,
            "sms_enabled": self.sms_enabled,
            "marketing_enabled": self.marketing_enabled,
        }


class NotificationDeliveryLog(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "notification_delivery_logs"

    notification_id: Mapped[str] = mapped_column(String(36), ForeignKey("notifications.id", ondelete="CASCADE"), nullable=False, index=True)
    channel: Mapped[str] = mapped_column(String(20), nullable=False)  # in_app, email, sms
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
