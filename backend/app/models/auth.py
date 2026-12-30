from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, iso, utcnow


class Role(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "roles"

    name: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(String(255))


class User(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "users"

    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    mobile: Mapped[str] = mapped_column(String(15), unique=True, nullable=False, index=True)
    email: Mapped[str | None] = mapped_column(String(180), unique=True, nullable=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_mobile_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False, index=True)  # active, suspended, pending
    terms_accepted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    privacy_accepted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    preferred_language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user_roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")
    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    addresses = relationship("Address", back_populates="user", cascade="all, delete-orphan")

    @property
    def role_names(self) -> list[str]:
        return [ur.role.name for ur in self.user_roles if ur.is_active and ur.role]

    def has_role(self, role_name: str) -> bool:
        return role_name in self.role_names

    def to_public_dict(self) -> dict:
        prof = self.profile
        return {
            "id": self.id,
            "full_name": self.full_name,
            "farm_name": prof.farm_name if prof else None,
            "business_type": prof.business_type if prof else None,
            "city": prof.city if prof else None,
            "district": prof.district if prof else None,
            "state": prof.state if prof else None,
            "avatar_url": prof.avatar_url if prof else None,
            "seller_verification_status": prof.seller_verification_status if prof else "unverified",
            "years_of_experience": prof.years_of_experience if prof else None,
            "farm_description": prof.farm_description if prof else None,
            "is_verified_seller": bool(prof and prof.seller_verification_status == "verified"),
            "is_demo_data": self.is_demo_data,
        }

    def to_dict(self, include_private: bool = False) -> dict:
        prof = self.profile
        data = {
            "id": self.id,
            "full_name": self.full_name,
            "roles": self.role_names,
            "status": self.status,
            "preferred_language": self.preferred_language,
            "is_mobile_verified": self.is_mobile_verified,
            "is_email_verified": self.is_email_verified,
            "is_demo_data": self.is_demo_data,
            "created_at": iso(self.created_at),
            "last_login_at": iso(self.last_login_at),
            "profile": prof.to_dict(include_private=include_private) if prof else None,
        }
        if include_private:
            data["mobile"] = self.mobile
            data["email"] = self.email
            data["terms_accepted"] = self.terms_accepted
            data["privacy_accepted"] = self.privacy_accepted
        return data


class UserRole(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "user_roles"
    __table_args__ = (UniqueConstraint("user_id", "role_id", name="uq_user_role"),)

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role_id: Mapped[str] = mapped_column(String(36), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    activated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="user_roles")
    role = relationship("Role")


class Session(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "sessions"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    active_role: Mapped[str] = mapped_column(String(40), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ip_address: Mapped[str | None] = mapped_column(String(64))
    user_agent: Mapped[str | None] = mapped_column(String(255))

    user = relationship("User")


class OTPRequest(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "otp_requests"

    mobile: Mapped[str] = mapped_column(String(15), nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(30), default="login", nullable=False)
    code_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    provider: Mapped[str] = mapped_column(String(40), default="mock", nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    is_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class EmailOTPRequest(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "email_otp_requests"

    email: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(30), default="email_login", nullable=False)
    code_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    provider: Mapped[str] = mapped_column(String(40), default="smtp", nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    is_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class PasswordResetToken(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "password_reset_tokens"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class UserProfile(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "user_profiles"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(String(500))
    bio: Mapped[str | None] = mapped_column(Text)
    state: Mapped[str | None] = mapped_column(String(80), index=True)
    district: Mapped[str | None] = mapped_column(String(80), index=True)
    city: Mapped[str | None] = mapped_column(String(100))
    postal_code: Mapped[str | None] = mapped_column(String(10))

    # Seller / Farm details
    farm_name: Mapped[str | None] = mapped_column(String(160))
    farm_description: Mapped[str | None] = mapped_column(Text)
    years_of_experience: Mapped[int | None] = mapped_column(Integer)
    business_type: Mapped[str | None] = mapped_column(String(60))  # individual_farmer, dairy_farm, poultry_farm, breeder, trader
    animal_categories: Mapped[list | None] = mapped_column(JSON, default=list)
    seller_policies: Mapped[str | None] = mapped_column(Text)
    operating_hours: Mapped[str | None] = mapped_column(String(120))
    seller_verification_status: Mapped[str] = mapped_column(String(30), default="unverified", nullable=False, index=True)  # unverified, pending, verified, rejected, suspended
    payment_onboarding_status: Mapped[str] = mapped_column(String(30), default="not_started", nullable=False)  # not_started, pending, verified_mock, verified, rejected
    privacy_show_phone: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    privacy_show_email: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user = relationship("User", back_populates="profile")

    def to_dict(self, include_private: bool = False) -> dict:
        data = {
            "id": self.id,
            "avatar_url": self.avatar_url,
            "bio": self.bio,
            "state": self.state,
            "district": self.district,
            "city": self.city,
            "farm_name": self.farm_name,
            "farm_description": self.farm_description,
            "years_of_experience": self.years_of_experience,
            "business_type": self.business_type,
            "animal_categories": self.animal_categories or [],
            "seller_policies": self.seller_policies,
            "operating_hours": self.operating_hours,
            "seller_verification_status": self.seller_verification_status,
            "payment_onboarding_status": self.payment_onboarding_status,
            "is_verified_seller": self.seller_verification_status == "verified",
        }
        if include_private:
            data["postal_code"] = self.postal_code
            data["privacy_show_phone"] = self.privacy_show_phone
            data["privacy_show_email"] = self.privacy_show_email
        return data


class Address(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "addresses"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    label: Mapped[str] = mapped_column(String(60), default="Home", nullable=False)
    recipient_name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(15))
    address_line: Mapped[str] = mapped_column(Text, nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    district: Mapped[str] = mapped_column(String(80), nullable=False)
    state: Mapped[str] = mapped_column(String(80), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(10), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user = relationship("User", back_populates="addresses")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "label": self.label,
            "recipient_name": self.recipient_name,
            "phone": self.phone,
            "address_line": self.address_line,
            "city": self.city,
            "district": self.district,
            "state": self.state,
            "postal_code": self.postal_code,
            "is_default": self.is_default,
        }


class VerificationRecord(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "verification_records"
    __table_args__ = (Index("ix_verif_user_status", "user_id", "status"),)

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    verification_type: Mapped[str] = mapped_column(String(40), default="seller_identity", nullable=False)
    document_type: Mapped[str | None] = mapped_column(String(60))
    document_number_masked: Mapped[str | None] = mapped_column(String(60))
    document_url: Mapped[str | None] = mapped_column(String(500))
    farm_address_summary: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)  # pending, approved, rejected, info_requested, suspended
    reviewer_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    review_reason: Mapped[str | None] = mapped_column(Text)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_demo_verification: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user = relationship("User", foreign_keys=[user_id])
    reviewer = relationship("User", foreign_keys=[reviewer_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "user_name": self.user.full_name if self.user else None,
            "farm_name": self.user.profile.farm_name if self.user and self.user.profile else None,
            "verification_type": self.verification_type,
            "document_type": self.document_type,
            "document_number_masked": self.document_number_masked,
            "document_url": self.document_url,
            "farm_address_summary": self.farm_address_summary,
            "status": self.status,
            "review_reason": self.review_reason,
            "reviewed_at": iso(self.reviewed_at),
            "is_demo_verification": self.is_demo_verification,
            "created_at": iso(self.created_at),
        }
