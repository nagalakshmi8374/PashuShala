# Database Design — FarmConnect

All primary keys are UUID strings (`String(36)`), monetary amounts use fixed-precision `Numeric(12, 2)` / `Numeric(10, 2)`, rates use `Numeric(5, 4)`, and timestamps are UTC timezone-aware.

## Domain Table Groups

- **Auth & Users**: `roles`, `users`, `user_roles`, `sessions`, `otp_requests`, `password_reset_tokens`, `user_profiles`, `addresses`, `verification_records`
- **Marketplace**: `categories`, `category_fields`, `listings`, `listing_media`, `listing_attributes`, `listing_status_history`, `listing_reports`, `favorites`, `recently_viewed`
- **Inventory**: `inventory`, `inventory_transactions`, `reservations`
- **Shopping & Requests**: `carts`, `cart_items`, `purchase_requests`, `purchase_request_history`, `negotiation_offers`
- **Orders**: `orders`, `order_items`, `order_status_history`, `order_notes`
- **Payments & Accounting**: `payment_provider_accounts`, `seller_payment_accounts`, `payments`, `payment_attempts`, `payment_events` (unique `event_id` for webhook idempotency), `commissions` (unique `order_id` & `payment_id`), `settlements` (unique `order_id`), `refunds` (unique `idempotency_key`), `reconciliation_records`
- **Delivery & Collection**: `deliveries`, `delivery_status_history`, `collection_details`
- **Advertisements**: `advertisement_packages`, `advertisements`, `advertisement_events`
- **Communication**: `conversations`, `conversation_participants`, `messages`, `message_attachments`, `message_reports`, `notifications`, `notification_preferences`, `notification_delivery_logs`
- **Feedback & Support**: `reviews` (unique per order + reviewer + direction), `review_responses`, `review_reports`, `complaints`, `complaint_messages`, `complaint_attachments`, `support_tickets`
- **Administration**: `platform_settings`, `announcements`, `audit_logs`, `admin_notes`, `fraud_reports`, `contact_inquiries`

## Migrations

Initial Alembic migration lives in `backend/migrations/versions/a424d60c6007_initial_farmconnect_schema.py`.
Apply to PostgreSQL/Neon with:

```bash
cd backend
DATABASE_URL=postgresql://... FLASK_APP=app:create_app flask db upgrade
```
