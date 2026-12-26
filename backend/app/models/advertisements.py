from datetime import datetime
from decimal import Decimal
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, iso
from app.utils.money import fmt_money


class AdvertisementPackage(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "advertisement_packages"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    placement: Mapped[str] = mapped_column(String(60), default="homepage_featured", nullable=False)  # homepage_featured, category_featured, marketplace_promoted, search_promoted
    priority: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_sample_pricing: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "duration_days": self.duration_days,
            "price": fmt_money(self.price),
            "currency": self.currency,
            "placement": self.placement,
            "priority": self.priority,
            "is_active": self.is_active,
            "is_sample_pricing": self.is_sample_pricing,
        }


class Advertisement(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "advertisements"

    seller_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    listing_id: Mapped[str] = mapped_column(String(36), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False, index=True)
    package_id: Mapped[str] = mapped_column(String(36), ForeignKey("advertisement_packages.id", ondelete="RESTRICT"), nullable=False)

    placement: Mapped[str] = mapped_column(String(60), default="homepage_featured", nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    fee_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    payment_status: Mapped[str] = mapped_column(String(30), default="not_charged_dev", nullable=False)  # not_charged_dev, paid_mock, waived, paid
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False, index=True)  # draft, pending, awaiting_payment, under_review, approved, scheduled, active, paused, rejected, expired, cancelled, removed
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    approved_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    moderation_reason: Mapped[str | None] = mapped_column(Text)
    impressions_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    clicks_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    seller = relationship("User", foreign_keys=[seller_id])
    listing = relationship("Listing")
    package = relationship("AdvertisementPackage")

    def to_dict(self, include_listing: bool = True) -> dict:
        data = {
            "id": self.id,
            "seller_id": self.seller_id,
            "seller_name": self.seller.full_name if self.seller else None,
            "listing_id": self.listing_id,
            "listing_title": self.listing.title if self.listing else None,
            "package_id": self.package_id,
            "package_name": self.package.name if self.package else None,
            "duration_days": self.package.duration_days if self.package else None,
            "placement": self.placement,
            "priority": self.priority,
            "fee_amount": fmt_money(self.fee_amount),
            "payment_status": self.payment_status,
            "status": self.status,
            "starts_at": iso(self.starts_at),
            "ends_at": iso(self.ends_at),
            "moderation_reason": self.moderation_reason,
            "impressions_count": self.impressions_count,
            "clicks_count": self.clicks_count,
            "created_at": iso(self.created_at),
        }
        if include_listing and self.listing:
            data["listing"] = self.listing.to_dict(include_private=False, is_featured=True, active_ad_id=self.id)
        return data


class AdvertisementEvent(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "advertisement_events"

    advertisement_id: Mapped[str] = mapped_column(String(36), ForeignKey("advertisements.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(20), nullable=False)  # impression, click
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
