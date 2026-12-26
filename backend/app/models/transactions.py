from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, iso
from app.utils.money import fmt_money


class Cart(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "carts"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    items = relationship("CartItem", back_populates="cart", cascade="all, delete-orphan")


class CartItem(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "cart_items"
    __table_args__ = (
        UniqueConstraint("cart_id", "listing_id", name="uq_cart_listing"),
        CheckConstraint("quantity >= 1", name="ck_cart_item_qty_pos"),
    )

    cart_id: Mapped[str] = mapped_column(String(36), ForeignKey("carts.id", ondelete="CASCADE"), nullable=False, index=True)
    listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False, index=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    cart = relationship("Cart", back_populates="items")
    listing = relationship("Listing")

    def to_dict(self) -> dict:
        lst = self.listing
        unit_price = lst.price if lst else Decimal("0.00")
        subtotal = unit_price * self.quantity
        inv = lst.inventory if lst else None
        avail = inv.available_quantity if inv else (lst.quantity if lst and lst.status == "active" else 0)
        is_available = bool(lst and lst.status == "active" and avail >= self.quantity)
        return {
            "id": self.id,
            "listing_id": self.listing_id,
            "quantity": self.quantity,
            "unit_price": fmt_money(unit_price),
            "subtotal": fmt_money(subtotal),
            "is_available": is_available,
            "available_quantity": avail,
            "listing": lst.to_dict(include_private=False) if lst else None,
        }


class PurchaseRequest(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "purchase_requests"
    __table_args__ = (
        CheckConstraint("quantity >= 1", name="ck_pr_qty_pos"),
        CheckConstraint("requested_unit_price >= 0", name="ck_pr_price_non_neg"),
        Index("ix_pr_buyer_status", "buyer_id", "status"),
        Index("ix_pr_seller_status", "seller_id", "status"),
    )

    listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("listings.id", ondelete="RESTRICT"), nullable=False, index=True)
    buyer_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    seller_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)

    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    original_listing_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    requested_unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    agreed_unit_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)

    fulfillment_type: Mapped[str] = mapped_column(String(30), default="collection", nullable=False)  # collection, delivery
    delivery_address: Mapped[str | None] = mapped_column(Text)
    delivery_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    requested_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    message: Mapped[str | None] = mapped_column(Text)
    terms_accepted: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False, index=True)  # pending, accepted, rejected, counter_offered, expired, cancelled, converted_to_order
    last_actor_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    order_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    listing = relationship("Listing")
    buyer = relationship("User", foreign_keys=[buyer_id])
    seller = relationship("User", foreign_keys=[seller_id])
    offers = relationship("NegotiationOffer", back_populates="purchase_request", cascade="all, delete-orphan", order_by="NegotiationOffer.created_at.asc()")
    history = relationship("PurchaseRequestHistory", back_populates="purchase_request", cascade="all, delete-orphan", order_by="PurchaseRequestHistory.created_at.asc()")

    def to_dict(self) -> dict:
        eff_price = self.agreed_unit_price or self.requested_unit_price
        return {
            "id": self.id,
            "listing_id": self.listing_id,
            "listing_title": self.listing.title if self.listing else None,
            "listing_breed": self.listing.breed if self.listing else None,
            "listing_image": self.listing.cover_image if self.listing else None,
            "listing_status": self.listing.status if self.listing else None,
            "buyer_id": self.buyer_id,
            "buyer_name": self.buyer.full_name if self.buyer else None,
            "seller_id": self.seller_id,
            "seller_name": self.seller.full_name if self.seller else None,
            "seller_farm": self.seller.profile.farm_name if self.seller and self.seller.profile else None,
            "quantity": self.quantity,
            "original_listing_price": fmt_money(self.original_listing_price),
            "requested_unit_price": fmt_money(self.requested_unit_price),
            "agreed_unit_price": fmt_money(self.agreed_unit_price) if self.agreed_unit_price is not None else None,
            "total_estimated": fmt_money(eff_price * self.quantity + self.delivery_fee),
            "currency": self.currency,
            "fulfillment_type": self.fulfillment_type,
            "delivery_address": self.delivery_address,
            "delivery_fee": fmt_money(self.delivery_fee),
            "requested_date": iso(self.requested_date),
            "expires_at": iso(self.expires_at),
            "message": self.message,
            "status": self.status,
            "last_actor_id": self.last_actor_id,
            "order_id": self.order_id,
            "offers": [o.to_dict() for o in self.offers],
            "history": [h.to_dict() for h in self.history],
            "created_at": iso(self.created_at),
            "updated_at": iso(self.updated_at),
        }


class PurchaseRequestHistory(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "purchase_request_history"

    purchase_request_id: Mapped[str] = mapped_column(String(36), ForeignKey("purchase_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    from_status: Mapped[str | None] = mapped_column(String(30))
    to_status: Mapped[str] = mapped_column(String(30), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    note: Mapped[str | None] = mapped_column(Text)

    purchase_request = relationship("PurchaseRequest", back_populates="history")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "from_status": self.from_status,
            "to_status": self.to_status,
            "actor_id": self.actor_id,
            "note": self.note,
            "created_at": iso(self.created_at),
        }


class NegotiationOffer(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "negotiation_offers"

    purchase_request_id: Mapped[str] = mapped_column(String(36), ForeignKey("purchase_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    offered_by_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    offered_by_role: Mapped[str] = mapped_column(String(20), nullable=False)  # buyer, seller
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    message: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)  # active, accepted, rejected, superseded

    purchase_request = relationship("PurchaseRequest", back_populates="offers")
    offered_by = relationship("User")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "offered_by_id": self.offered_by_id,
            "offered_by_name": self.offered_by.full_name if self.offered_by else None,
            "offered_by_role": self.offered_by_role,
            "unit_price": fmt_money(self.unit_price),
            "message": self.message,
            "status": self.status,
            "created_at": iso(self.created_at),
        }


class Order(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("eligible_amount >= 0", name="ck_order_eligible_non_neg"),
        CheckConstraint("commission_amount >= 0", name="ck_order_comm_non_neg"),
        CheckConstraint("seller_allocation >= 0", name="ck_order_seller_non_neg"),
        Index("ix_order_buyer_status", "buyer_id", "status"),
        Index("ix_order_seller_status", "seller_id", "status"),
    )

    order_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    purchase_request_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("purchase_requests.id", ondelete="SET NULL"), nullable=True)
    buyer_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    seller_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)

    # Financial snapshot (fixed-precision decimal, never float)
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    eligible_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    delivery_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    commission_rate: Mapped[Decimal] = mapped_column(Numeric(5, 4), default=Decimal("0.1000"), nullable=False)
    commission_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    seller_allocation: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    paid_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    cancellation_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)

    # Statuses
    status: Mapped[str] = mapped_column(String(40), default="awaiting_payment", nullable=False, index=True)
    payment_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False, index=True)
    fulfillment_type: Mapped[str] = mapped_column(String(30), default="collection", nullable=False)  # collection, delivery
    settlement_status: Mapped[str] = mapped_column(String(30), default="not_eligible", nullable=False)

    # Cancellation info
    cancellation_reason: Mapped[str | None] = mapped_column(String(120))
    cancellation_note: Mapped[str | None] = mapped_column(Text)
    cancelled_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    buyer = relationship("User", foreign_keys=[buyer_id])
    seller = relationship("User", foreign_keys=[seller_id])
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    status_history = relationship("OrderStatusHistory", back_populates="order", cascade="all, delete-orphan", order_by="OrderStatusHistory.created_at.asc()")
    notes = relationship("OrderNote", back_populates="order", cascade="all, delete-orphan", order_by="OrderNote.created_at.asc()")
    delivery = relationship("Delivery", back_populates="order", uselist=False, cascade="all, delete-orphan")
    collection = relationship("CollectionDetail", back_populates="order", uselist=False, cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="order")
    commission = relationship("Commission", back_populates="order", uselist=False)
    settlement = relationship("Settlement", back_populates="order", uselist=False)

    def to_dict(self, include_details: bool = False) -> dict:
        data = {
            "id": self.id,
            "order_number": self.order_number,
            "purchase_request_id": self.purchase_request_id,
            "buyer_id": self.buyer_id,
            "buyer_name": self.buyer.full_name if self.buyer else None,
            "seller_id": self.seller_id,
            "seller_name": self.seller.full_name if self.seller else None,
            "seller_farm": self.seller.profile.farm_name if self.seller and self.seller.profile else None,
            "currency": self.currency,
            "eligible_amount": fmt_money(self.eligible_amount),
            "delivery_fee": fmt_money(self.delivery_fee),
            "total_amount": fmt_money(self.total_amount),
            "commission_rate": str(self.commission_rate),
            "commission_amount": fmt_money(self.commission_amount),
            "seller_allocation": fmt_money(self.seller_allocation),
            "paid_amount": fmt_money(self.paid_amount),
            "cancellation_fee": fmt_money(self.cancellation_fee),
            "status": self.status,
            "payment_status": self.payment_status,
            "fulfillment_type": self.fulfillment_type,
            "settlement_status": self.settlement_status,
            "cancellation_reason": self.cancellation_reason,
            "cancellation_note": self.cancellation_note,
            "cancelled_at": iso(self.cancelled_at),
            "completed_at": iso(self.completed_at),
            "is_demo_data": self.is_demo_data,
            "items": [i.to_dict() for i in self.items],
            "created_at": iso(self.created_at),
            "updated_at": iso(self.updated_at),
        }
        if include_details:
            data["status_history"] = [h.to_dict() for h in self.status_history]
            data["delivery"] = self.delivery.to_dict() if self.delivery else None
            data["collection"] = self.collection.to_dict() if self.collection else None
            data["payments"] = [p.to_dict() for p in self.payments]
            data["commission"] = self.commission.to_dict() if self.commission else None
            data["settlement"] = self.settlement.to_dict() if self.settlement else None
            data["notes"] = [n.to_dict() for n in self.notes if not n.is_internal]
        return data


class OrderItem(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "order_items"

    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("listings.id", ondelete="RESTRICT"), nullable=False, index=True)
    listing_title_snapshot: Mapped[str] = mapped_column(String(180), nullable=False)
    breed_snapshot: Mapped[str | None] = mapped_column(String(120))
    image_snapshot: Mapped[str | None] = mapped_column(String(500))
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    order = relationship("Order", back_populates="items")
    listing = relationship("Listing")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "listing_id": self.listing_id,
            "title": self.listing_title_snapshot,
            "breed": self.breed_snapshot,
            "image": self.image_snapshot,
            "quantity": self.quantity,
            "unit_price": fmt_money(self.unit_price),
            "subtotal": fmt_money(self.subtotal),
        }


class OrderStatusHistory(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "order_status_history"

    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    from_status: Mapped[str | None] = mapped_column(String(40))
    to_status: Mapped[str] = mapped_column(String(40), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    reason: Mapped[str | None] = mapped_column(Text)

    order = relationship("Order", back_populates="status_history")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "from_status": self.from_status,
            "to_status": self.to_status,
            "actor_id": self.actor_id,
            "reason": self.reason,
            "created_at": iso(self.created_at),
        }


class OrderNote(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "order_notes"

    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    note: Mapped[str] = mapped_column(Text, nullable=False)
    is_internal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    order = relationship("Order", back_populates="notes")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "author_id": self.author_id,
            "note": self.note,
            "is_internal": self.is_internal,
            "created_at": iso(self.created_at),
        }
