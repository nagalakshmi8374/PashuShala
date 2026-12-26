from datetime import datetime
from decimal import Decimal
from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, iso
from app.utils.money import fmt_money


class Delivery(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "deliveries"

    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    mode: Mapped[str] = mapped_column(String(30), default="seller_arranged", nullable=False)  # seller_arranged, third_party
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)  # not_selected, pending, confirmed, ready, in_transit, arrived, delivered, failed, cancelled
    delivery_address: Mapped[str | None] = mapped_column(Text)
    delivery_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    scheduled_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    transport_details: Mapped[str | None] = mapped_column(Text)
    welfare_acknowledged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    order = relationship("Order", back_populates="delivery")
    history = relationship("DeliveryStatusHistory", back_populates="delivery", cascade="all, delete-orphan", order_by="DeliveryStatusHistory.created_at.asc()")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "mode": self.mode,
            "status": self.status,
            "delivery_address": self.delivery_address,
            "delivery_fee": fmt_money(self.delivery_fee),
            "scheduled_date": iso(self.scheduled_date),
            "transport_details": self.transport_details,
            "welfare_acknowledged": self.welfare_acknowledged,
            "delivered_at": iso(self.delivered_at),
            "tracking_note": "Manual seller/admin status updates (no live GPS tracking in MVP)",
            "history": [h.to_dict() for h in self.history],
        }


class DeliveryStatusHistory(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "delivery_status_history"

    delivery_id: Mapped[str] = mapped_column(String(36), ForeignKey("deliveries.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    actor_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))

    delivery = relationship("Delivery", back_populates="history")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "status": self.status,
            "note": self.note,
            "actor_id": self.actor_id,
            "created_at": iso(self.created_at),
        }


class CollectionDetail(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "collection_details"

    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    collection_location: Mapped[str | None] = mapped_column(Text)
    scheduled_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)  # pending, confirmed, ready, collection_completed, cancelled
    seller_handover_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    buyer_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)

    order = relationship("Order", back_populates="collection")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "collection_location": self.collection_location,
            "scheduled_date": iso(self.scheduled_date),
            "status": self.status,
            "seller_handover_at": iso(self.seller_handover_at),
            "buyer_confirmed_at": iso(self.buyer_confirmed_at),
            "notes": self.notes,
        }
