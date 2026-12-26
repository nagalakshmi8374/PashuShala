from datetime import datetime
from decimal import Decimal
from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKeyMixin, iso
from app.utils.money import fmt_money


class PaymentProviderAccount(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "payment_provider_accounts"

    provider: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    mode: Mapped[str] = mapped_column(String(20), default="mock", nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    approval_status: Mapped[str] = mapped_column(String(30), default="pending_approval", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)


class SellerPaymentAccount(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "seller_payment_accounts"

    seller_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), unique=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(40), default="mock", nullable=False)
    provider_account_id: Mapped[str | None] = mapped_column(String(120), unique=True)
    account_holder_name: Mapped[str | None] = mapped_column(String(120))
    bank_name: Mapped[str | None] = mapped_column(String(120))
    account_number_masked: Mapped[str | None] = mapped_column(String(40))
    ifsc_code: Mapped[str | None] = mapped_column(String(20))
    upi_id_masked: Mapped[str | None] = mapped_column(String(80))
    onboarding_status: Mapped[str] = mapped_column(String(30), default="not_started", nullable=False)  # not_started, pending, verified_mock, verified, rejected
    is_mock: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "seller_id": self.seller_id,
            "provider": self.provider,
            "provider_account_id": self.provider_account_id,
            "account_holder_name": self.account_holder_name,
            "bank_name": self.bank_name,
            "account_number_masked": self.account_number_masked,
            "ifsc_code": self.ifsc_code,
            "upi_id_masked": self.upi_id_masked,
            "onboarding_status": self.onboarding_status,
            "is_mock": self.is_mock,
            "updated_at": iso(self.updated_at),
        }


class Payment(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="ck_payment_amount_non_neg"),
        Index("ix_payment_order_status", "order_id", "status"),
    )

    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False, index=True)
    buyer_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    seller_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)

    payment_type: Mapped[str] = mapped_column(String(20), default="full", nullable=False)  # full, advance, balance
    provider: Mapped[str] = mapped_column(String(40), default="mock", nullable=False)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    provider_order_id: Mapped[str | None] = mapped_column(String(120), unique=True, index=True)
    provider_payment_id: Mapped[str | None] = mapped_column(String(120), unique=True, index=True)
    payment_method: Mapped[str | None] = mapped_column(String(40))

    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    eligible_animal_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    delivery_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    processing_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    processing_fee_tax: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    fee_borne_by: Mapped[str] = mapped_column(String(20), default="platform", nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)

    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False, index=True)  # pending, initiated, processing, successful, failed, cancelled, refunded, partially_refunded, reconciliation_required
    reconciliation_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)  # pending, matched, mismatch
    failure_reason: Mapped[str | None] = mapped_column(Text)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    order = relationship("Order", back_populates="payments")
    buyer = relationship("User", foreign_keys=[buyer_id])
    seller = relationship("User", foreign_keys=[seller_id])
    attempts = relationship("PaymentAttempt", back_populates="payment", cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_id": self.order_id,
            "order_number": self.order.order_number if self.order else None,
            "buyer_id": self.buyer_id,
            "buyer_name": self.buyer.full_name if self.buyer else None,
            "seller_id": self.seller_id,
            "seller_name": self.seller.full_name if self.seller else None,
            "payment_type": self.payment_type,
            "provider": self.provider,
            "is_mock": self.is_mock,
            "mode_label": "DEVELOPMENT / TEST PAYMENT MODE" if self.is_mock else "LIVE",
            "provider_order_id": self.provider_order_id,
            "provider_payment_id": self.provider_payment_id,
            "payment_method": self.payment_method,
            "amount": fmt_money(self.amount),
            "eligible_animal_amount": fmt_money(self.eligible_animal_amount),
            "delivery_amount": fmt_money(self.delivery_amount),
            "processing_fee": fmt_money(self.processing_fee),
            "processing_fee_tax": fmt_money(self.processing_fee_tax),
            "fee_borne_by": self.fee_borne_by,
            "currency": self.currency,
            "status": self.status,
            "reconciliation_status": self.reconciliation_status,
            "failure_reason": self.failure_reason,
            "paid_at": iso(self.paid_at),
            "is_demo_data": self.is_demo_data,
            "created_at": iso(self.created_at),
        }


class PaymentAttempt(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "payment_attempts"

    payment_id: Mapped[str] = mapped_column(String(36), ForeignKey("payments.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_attempt_ref: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    outcome: Mapped[str | None] = mapped_column(String(40))
    failure_reason: Mapped[str | None] = mapped_column(Text)
    raw_response: Mapped[dict | None] = mapped_column(JSON)

    payment = relationship("Payment", back_populates="attempts")


class PaymentEvent(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "payment_events"

    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    event_id: Mapped[str] = mapped_column(String(140), unique=True, nullable=False, index=True)  # Idempotency guard!
    event_type: Mapped[str] = mapped_column(String(60), nullable=False)
    payment_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("payments.id", ondelete="SET NULL"), index=True)
    signature_valid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    processed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSON)
    processing_note: Mapped[str | None] = mapped_column(Text)


class Commission(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "commissions"
    __table_args__ = (
        CheckConstraint("gross_commission >= 0", name="ck_comm_gross_non_neg"),
        CheckConstraint("seller_allocation >= 0", name="ck_comm_seller_non_neg"),
    )

    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id", ondelete="RESTRICT"), unique=True, nullable=False, index=True)
    payment_id: Mapped[str] = mapped_column(String(36), ForeignKey("payments.id", ondelete="RESTRICT"), unique=True, nullable=False)
    seller_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    category_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("categories.id", ondelete="SET NULL"), index=True)

    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    eligible_sale_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    commission_rate: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    gross_commission: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    refunded_commission: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    net_commission: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    processing_cost_borne: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    seller_allocation: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    seller_adjustment: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="recognized", nullable=False)  # recognized, partially_reversed, reversed
    is_mock: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    order = relationship("Order", back_populates="commission")
    seller = relationship("User")
    category = relationship("Category")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_id": self.order_id,
            "order_number": self.order.order_number if self.order else None,
            "payment_id": self.payment_id,
            "seller_id": self.seller_id,
            "seller_name": self.seller.full_name if self.seller else None,
            "category_id": self.category_id,
            "category_name": self.category.name if self.category else None,
            "currency": self.currency,
            "eligible_sale_amount": fmt_money(self.eligible_sale_amount),
            "commission_rate": str(self.commission_rate),
            "gross_commission": fmt_money(self.gross_commission),
            "refunded_commission": fmt_money(self.refunded_commission),
            "net_commission": fmt_money(self.net_commission),
            "processing_cost_borne": fmt_money(self.processing_cost_borne),
            "seller_allocation": fmt_money(self.seller_allocation),
            "seller_adjustment": fmt_money(self.seller_adjustment),
            "status": self.status,
            "is_mock": self.is_mock,
            "effective_at": iso(self.effective_at),
            "created_at": iso(self.created_at),
        }


class Settlement(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "settlements"

    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id", ondelete="RESTRICT"), unique=True, nullable=False, index=True)
    payment_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("payments.id", ondelete="SET NULL"))
    seller_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(40), default="mock", nullable=False)
    provider_transfer_ref: Mapped[str | None] = mapped_column(String(120), unique=True)
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    gross_seller_share: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    adjustments: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    net_payable: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False, index=True)  # not_eligible, pending, allocated, on_hold, processing, settled, failed, reversed, adjusted
    hold_reason: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    order = relationship("Order", back_populates="settlement")
    seller = relationship("User")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_id": self.order_id,
            "order_number": self.order.order_number if self.order else None,
            "payment_id": self.payment_id,
            "seller_id": self.seller_id,
            "seller_name": self.seller.full_name if self.seller else None,
            "provider": self.provider,
            "provider_transfer_ref": self.provider_transfer_ref,
            "currency": self.currency,
            "gross_seller_share": fmt_money(self.gross_seller_share),
            "adjustments": fmt_money(self.adjustments),
            "net_payable": fmt_money(self.net_payable),
            "status": self.status,
            "hold_reason": self.hold_reason,
            "notes": self.notes,
            "is_mock": self.is_mock,
            "settled_at": iso(self.settled_at),
            "created_at": iso(self.created_at),
        }


class Refund(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "refunds"

    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False, index=True)
    payment_id: Mapped[str] = mapped_column(String(36), ForeignKey("payments.id", ondelete="RESTRICT"), nullable=False, index=True)
    requested_by_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    reviewed_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))

    idempotency_key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    provider_refund_id: Mapped[str | None] = mapped_column(String(120), unique=True)
    refund_type: Mapped[str] = mapped_column(String(20), default="full", nullable=False)  # full, partial
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    commission_reversal: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    seller_adjustment: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    admin_note: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="requested", nullable=False, index=True)  # requested, under_review, approved, rejected, processing, completed, failed
    is_mock: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    order = relationship("Order")
    payment = relationship("Payment")
    requested_by = relationship("User", foreign_keys=[requested_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_id": self.order_id,
            "order_number": self.order.order_number if self.order else None,
            "payment_id": self.payment_id,
            "requested_by_id": self.requested_by_id,
            "requested_by_name": self.requested_by.full_name if self.requested_by else None,
            "provider_refund_id": self.provider_refund_id,
            "refund_type": self.refund_type,
            "currency": self.currency,
            "amount": fmt_money(self.amount),
            "commission_reversal": fmt_money(self.commission_reversal),
            "seller_adjustment": fmt_money(self.seller_adjustment),
            "reason": self.reason,
            "admin_note": self.admin_note,
            "status": self.status,
            "is_mock": self.is_mock,
            "processed_at": iso(self.processed_at),
            "created_at": iso(self.created_at),
        }


class ReconciliationRecord(db.Model, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "reconciliation_records"

    payment_id: Mapped[str] = mapped_column(String(36), ForeignKey("payments.id", ondelete="CASCADE"), nullable=False, index=True)
    internal_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    provider_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    internal_status: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_status: Mapped[str | None] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30), default="matched", nullable=False)  # matched, mismatch, resolved
    discrepancy_note: Mapped[str | None] = mapped_column(Text)
    checked_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "payment_id": self.payment_id,
            "internal_amount": fmt_money(self.internal_amount),
            "provider_amount": fmt_money(self.provider_amount) if self.provider_amount is not None else None,
            "internal_status": self.internal_status,
            "provider_status": self.provider_status,
            "status": self.status,
            "discrepancy_note": self.discrepancy_note,
            "created_at": iso(self.created_at),
        }
