from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, JSON, Numeric, String, Text, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, iso
from app.utils.money import fmt_money


class Category(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "categories"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    group_name: Mapped[str] = mapped_column(String(60), default="Livestock", nullable=False)  # Dairy Animals, Livestock, Poultry, Birds, Other Farm Animals
    parent_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    description: Mapped[str | None] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(String(500))
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_restricted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allow_multi_quantity: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    fields = relationship("CategoryField", back_populates="category", cascade="all, delete-orphan", order_by="CategoryField.display_order")
    subcategories = relationship("Category", backref=db.backref("parent", remote_side="Category.id"))

    def to_dict(self, include_fields: bool = False) -> dict:
        data = {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "group_name": self.group_name,
            "parent_id": self.parent_id,
            "description": self.description,
            "image_url": self.image_url,
            "display_order": self.display_order,
            "is_enabled": self.is_enabled,
            "is_restricted": self.is_restricted,
            "allow_multi_quantity": self.allow_multi_quantity,
            "is_archived": self.is_archived,
        }
        if include_fields:
            data["fields"] = [f.to_dict() for f in self.fields]
        return data


class CategoryField(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "category_fields"
    __table_args__ = (UniqueConstraint("category_id", "field_key", name="uq_category_field_key"),)

    category_id: Mapped[str] = mapped_column(String(36), ForeignKey("categories.id", ondelete="CASCADE"), nullable=False, index=True)
    field_key: Mapped[str] = mapped_column(String(60), nullable=False)
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    field_type: Mapped[str] = mapped_column(String(30), default="text", nullable=False)  # text, number, select, boolean, textarea
    options: Mapped[list | None] = mapped_column(JSON, default=list)
    unit: Mapped[str | None] = mapped_column(String(30))
    is_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    category = relationship("Category", back_populates="fields")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "field_key": self.field_key,
            "label": self.label,
            "field_type": self.field_type,
            "options": self.options or [],
            "unit": self.unit,
            "is_required": self.is_required,
            "display_order": self.display_order,
        }


class Listing(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "listings"
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_listing_price_non_neg"),
        CheckConstraint("quantity >= 1", name="ck_listing_qty_positive"),
        Index("ix_listing_status_cat", "status", "category_id"),
        Index("ix_listing_location", "state", "district"),
    )

    seller_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    category_id: Mapped[str] = mapped_column(String(36), ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True)

    title: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    breed: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    gender: Mapped[str | None] = mapped_column(String(30))  # female, male, mixed, not_applicable
    age_months: Mapped[int | None] = mapped_column(Integer)
    age_label: Mapped[str | None] = mapped_column(String(60))
    color: Mapped[str | None] = mapped_column(String(60))
    identification_number: Mapped[str | None] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(Text, nullable=False)

    # Seller-provided health disclosures (NOT veterinary certification)
    health_summary: Mapped[str | None] = mapped_column(Text)
    vaccination_info: Mapped[str | None] = mapped_column(Text)
    milk_production_lpd: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))

    # Pricing
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    unit_type: Mapped[str] = mapped_column(String(30), default="animal", nullable=False)  # animal, bird, pair, lot
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    negotiation_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    min_acceptable_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))  # PRIVATE to seller

    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    available_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Fulfillment options
    collection_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    delivery_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    delivery_fee_estimate: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    delivery_terms: Mapped[str | None] = mapped_column(Text)

    # Location
    state: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    postal_code: Mapped[str | None] = mapped_column(String(10))
    private_collection_address: Mapped[str | None] = mapped_column(Text)  # PRIVATE until authorized order

    # Compliance declarations
    seller_declaration_accepted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    commission_terms_accepted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Lifecycle & moderation
    status: Mapped[str] = mapped_column(String(30), default="draft", nullable=False, index=True)
    moderation_reason: Mapped[str | None] = mapped_column(Text)
    is_suspicious: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    views_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    clicks_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    seller = relationship("User", foreign_keys=[seller_id])
    category = relationship("Category")
    media = relationship("ListingMedia", back_populates="listing", cascade="all, delete-orphan", order_by="ListingMedia.display_order")
    attributes = relationship("ListingAttribute", back_populates="listing", cascade="all, delete-orphan")
    inventory = relationship("Inventory", back_populates="listing", uselist=False, cascade="all, delete-orphan")
    status_history = relationship("ListingStatusHistory", back_populates="listing", cascade="all, delete-orphan", order_by="ListingStatusHistory.created_at.desc()")

    @property
    def cover_image(self) -> str:
        if self.media:
            for m in self.media:
                if m.is_cover:
                    return m.url
            return self.media[0].url
        return "/images/placeholder-animal.svg"

    def to_dict(self, include_private: bool = False, include_seller: bool = True, is_featured: bool = False, active_ad_id: str | None = None) -> dict:
        inv = self.inventory
        data = {
            "id": self.id,
            "seller_id": self.seller_id,
            "category_id": self.category_id,
            "category_name": self.category.name if self.category else None,
            "category_slug": self.category.slug if self.category else None,
            "category_group": self.category.group_name if self.category else None,
            "allow_multi_quantity": bool(self.category.allow_multi_quantity) if self.category else False,
            "title": self.title,
            "breed": self.breed,
            "gender": self.gender,
            "age_months": self.age_months,
            "age_label": self.age_label,
            "color": self.color,
            "identification_number": self.identification_number,
            "description": self.description,
            "health_summary": self.health_summary,
            "health_disclosure_note": "Seller-provided information (not independently veterinary-verified)",
            "vaccination_info": self.vaccination_info,
            "milk_production_lpd": fmt_money(self.milk_production_lpd) if self.milk_production_lpd is not None else None,
            "weight_kg": fmt_money(self.weight_kg) if self.weight_kg is not None else None,
            "price": fmt_money(self.price),
            "unit_type": self.unit_type,
            "currency": self.currency,
            "negotiation_enabled": self.negotiation_enabled,
            "quantity": self.quantity,
            "available_quantity": inv.available_quantity if inv else (self.quantity if self.status == "active" else 0),
            "reserved_quantity": inv.reserved_quantity if inv else 0,
            "sold_quantity": inv.sold_quantity if inv else 0,
            "inventory_status": inv.status if inv else "available",
            "collection_available": self.collection_available,
            "delivery_available": self.delivery_available,
            "delivery_fee_estimate": fmt_money(self.delivery_fee_estimate),
            "delivery_terms": self.delivery_terms,
            "state": self.state,
            "district": self.district,
            "city": self.city,
            "location_label": f"{self.city}, {self.district}, {self.state}",
            "status": self.status,
            "is_featured": is_featured,
            "active_ad_id": active_ad_id,
            "is_demo_data": self.is_demo_data,
            "views_count": self.views_count,
            "clicks_count": self.clicks_count,
            "cover_image": self.cover_image,
            "media": [m.to_dict() for m in self.media],
            "attributes": {a.field_key: a.field_value for a in self.attributes},
            "published_at": iso(self.published_at),
            "expires_at": iso(self.expires_at),
            "available_from": iso(self.available_from),
            "created_at": iso(self.created_at),
            "updated_at": iso(self.updated_at),
        }
        if include_seller and self.seller:
            data["seller"] = self.seller.to_public_dict()
        if include_private:
            data["min_acceptable_price"] = fmt_money(self.min_acceptable_price) if self.min_acceptable_price is not None else None
            data["postal_code"] = self.postal_code
            data["private_collection_address"] = self.private_collection_address
            data["moderation_reason"] = self.moderation_reason
            data["is_suspicious"] = self.is_suspicious
            data["seller_declaration_accepted"] = self.seller_declaration_accepted
            data["commission_terms_accepted"] = self.commission_terms_accepted
            data["status_history"] = [h.to_dict() for h in self.status_history]
        return data


class ListingMedia(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "listing_media"

    listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False, index=True)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    media_type: Mapped[str] = mapped_column(String(20), default="image", nullable=False)
    alt_text: Mapped[str | None] = mapped_column(String(200))
    is_cover: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    listing = relationship("Listing", back_populates="media")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "url": self.url,
            "media_type": self.media_type,
            "alt_text": self.alt_text,
            "is_cover": self.is_cover,
            "display_order": self.display_order,
        }


class ListingAttribute(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "listing_attributes"
    __table_args__ = (UniqueConstraint("listing_id", "field_key", name="uq_listing_attr_key"),)

    listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False, index=True)
    field_key: Mapped[str] = mapped_column(String(60), nullable=False)
    field_value: Mapped[str] = mapped_column(Text, nullable=False)

    listing = relationship("Listing", back_populates="attributes")


class ListingStatusHistory(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "listing_status_history"

    listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False, index=True)
    from_status: Mapped[str | None] = mapped_column(String(30))
    to_status: Mapped[str] = mapped_column(String(30), nullable=False)
    actor_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    reason: Mapped[str | None] = mapped_column(Text)

    listing = relationship("Listing", back_populates="status_history")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "from_status": self.from_status,
            "to_status": self.to_status,
            "actor_id": self.actor_id,
            "reason": self.reason,
            "created_at": iso(self.created_at),
        }


class ListingReport(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "listing_reports"

    listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False, index=True)
    reporter_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    reason_category: Mapped[str] = mapped_column(String(60), nullable=False)  # animal_cruelty, prohibited_species, fraud, misleading_health, duplicate, inappropriate_media, ownership
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="open", nullable=False, index=True)
    admin_notes: Mapped[str | None] = mapped_column(Text)
    resolved_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    listing = relationship("Listing")
    reporter = relationship("User", foreign_keys=[reporter_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "listing_id": self.listing_id,
            "listing_title": self.listing.title if self.listing else None,
            "reporter_id": self.reporter_id,
            "reporter_name": self.reporter.full_name if self.reporter else "Anonymous",
            "reason_category": self.reason_category,
            "description": self.description,
            "status": self.status,
            "admin_notes": self.admin_notes,
            "resolved_at": iso(self.resolved_at),
            "created_at": iso(self.created_at),
        }


class Favorite(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "favorites"
    __table_args__ = (UniqueConstraint("user_id", "listing_id", name="uq_favorite_user_listing"),)

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False, index=True)

    listing = relationship("Listing")


class RecentlyViewed(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "recently_viewed"
    __table_args__ = (UniqueConstraint("user_id", "listing_id", name="uq_recent_user_listing"),)

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False, index=True)
    viewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    listing = relationship("Listing")
