from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, iso


class Inventory(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "inventory"
    __table_args__ = (
        CheckConstraint("total_quantity >= 0", name="ck_inv_total_non_neg"),
        CheckConstraint("available_quantity >= 0", name="ck_inv_avail_non_neg"),
        CheckConstraint("reserved_quantity >= 0", name="ck_inv_res_non_neg"),
        CheckConstraint("sold_quantity >= 0", name="ck_inv_sold_non_neg"),
    )

    listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("listings.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    seller_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    total_quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    available_quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    reserved_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sold_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unavailable_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="available", nullable=False, index=True)  # available, reserved, sold, unavailable

    listing = relationship("Listing", back_populates="inventory")
    transactions = relationship("InventoryTransaction", back_populates="inventory", cascade="all, delete-orphan", order_by="InventoryTransaction.created_at.desc()")
    reservations = relationship("Reservation", back_populates="inventory", cascade="all, delete-orphan")

    def to_dict(self, include_history: bool = False) -> dict:
        data = {
            "id": self.id,
            "listing_id": self.listing_id,
            "listing_title": self.listing.title if self.listing else None,
            "listing_status": self.listing.status if self.listing else None,
            "breed": self.listing.breed if self.listing else None,
            "seller_id": self.seller_id,
            "total_quantity": self.total_quantity,
            "available_quantity": self.available_quantity,
            "reserved_quantity": self.reserved_quantity,
            "sold_quantity": self.sold_quantity,
            "unavailable_quantity": self.unavailable_quantity,
            "status": self.status,
            "updated_at": iso(self.updated_at),
        }
        if include_history:
            data["history"] = [t.to_dict() for t in self.transactions[:25]]
        return data


class InventoryTransaction(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "inventory_transactions"

    inventory_id: Mapped[str] = mapped_column(String(36), ForeignKey("inventory.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    transaction_type: Mapped[str] = mapped_column(String(40), nullable=False)  # initial, reserve, release, sell, restock, unavailable, admin_adjust
    quantity_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    reference_type: Mapped[str | None] = mapped_column(String(40))
    reference_id: Mapped[str | None] = mapped_column(String(36))
    notes: Mapped[str | None] = mapped_column(Text)

    inventory = relationship("Inventory", back_populates="transactions")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "transaction_type": self.transaction_type,
            "quantity_delta": self.quantity_delta,
            "reference_type": self.reference_type,
            "reference_id": self.reference_id,
            "notes": self.notes,
            "created_at": iso(self.created_at),
        }


class Reservation(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "reservations"

    inventory_id: Mapped[str] = mapped_column(String(36), ForeignKey("inventory.id", ondelete="CASCADE"), nullable=False, index=True)
    listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False, index=True)
    buyer_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    order_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    purchase_request_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False, index=True)  # active, released, converted_to_sold, expired
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    inventory = relationship("Inventory", back_populates="reservations")
