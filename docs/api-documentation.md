# API Documentation — FarmConnect REST API (`/api/v1`)

All endpoints return a consistent JSON envelope:
- Success: `{ "success": true, "message": "...", "data": ..., "metadata": { ... } }`
- Error: `{ "success": false, "error_code": "...", "message": "...", "field_errors": { ... } }`

Authentication accepts either `Authorization: Bearer <token>` or HttpOnly cookie `fc_access_token`.

## Public & System
- `GET /api/v1/health` — Database & environment health check
- `GET /api/v1/config/public` — Public platform configuration & mock mode flags
- `GET /api/v1/stats/public` — Real DB-backed public marketplace counts
- `GET /api/v1/testimonials` — Approved buyer reviews
- `POST /api/v1/contact` — Submit contact inquiry
- `GET /api/v1/categories`, `GET /api/v1/categories/:slug`, `GET /api/v1/categories/:slug/fields`
- `GET /api/v1/listings`, `GET /api/v1/listings/search`, `GET /api/v1/listings/featured`, `GET /api/v1/listings/:id`
- `POST /api/v1/listings/:id/report`
- `GET /api/v1/advertisement-packages`, `GET /api/v1/advertisements/active`, `POST /api/v1/advertisements/:id/event`

## Auth & Profile
- `POST /api/v1/auth/register`, `/request-otp`, `/verify-otp`, `/login`, `/logout`, `/forgot-password`, `/reset-password`
- `GET /api/v1/auth/me`, `POST /api/v1/auth/activate-role`, `POST /api/v1/auth/switch-role`
- `GET/PATCH /api/v1/profile`, `POST /api/v1/profile/avatar`
- `GET/POST /api/v1/profile/addresses`, `PATCH/DELETE /api/v1/profile/addresses/:id`
- `POST /api/v1/profile/seller-verification`, `POST /api/v1/profile/payment-onboarding`

## Buyer
- `GET /api/v1/buyer/dashboard`, `/orders`, `/orders/:id`, `/payments`, `/purchase-requests`
- `POST /api/v1/buyer/purchase-requests`, `POST /api/v1/buyer/purchase-requests/:id/accept-counter`, `PATCH /api/v1/buyer/purchase-requests/:id/cancel`
- `GET/POST /api/v1/wishlist`, `DELETE /api/v1/wishlist/:id`
- `GET /api/v1/cart`, `POST /api/v1/cart/items`, `PATCH/DELETE /api/v1/cart/items/:id`, `POST /api/v1/cart/validate`

## Seller
- `GET /api/v1/seller/dashboard`, `/listings`, `/listings/:id`, `/inventory`, `/purchase-requests`, `/orders`, `/earnings`, `/settlements`, `/advertisements`
- `POST /api/v1/seller/listings`, `PATCH /api/v1/seller/listings/:id`, `DELETE /api/v1/seller/listings/:id`
- `POST /api/v1/seller/listings/:id/submit`, `/pause`, `/resume`, `/media`
- `POST /api/v1/seller/media/upload`
- `POST /api/v1/seller/purchase-requests/:id/accept`, `/reject`, `/counter-offer`
- `POST /api/v1/seller/orders/:id/fulfill`
- `POST /api/v1/seller/advertisements`

## Orders & Payments
- `POST /api/v1/orders`, `GET /api/v1/orders/:id`, `GET /api/v1/orders/:id/history`
- `GET /api/v1/orders/:id/cancellation-preview`, `POST /api/v1/orders/:id/cancel`
- `POST /api/v1/orders/:id/confirm-receipt`, `POST /api/v1/orders/:id/report-issue`
- `POST /api/v1/payments/create-order`, `POST /api/v1/payments/verify`, `POST /api/v1/payments/webhook`
- `GET /api/v1/payments/:id`, `POST /api/v1/payments/:id/refund-request`

## Communication, Reviews & Complaints
- `GET/POST /api/v1/conversations`, `GET/POST /api/v1/conversations/:id/messages`, `POST /api/v1/conversations/:id/block`, `POST /api/v1/messages/:id/report`
- `GET /api/v1/notifications`, `PATCH /api/v1/notifications/:id/read`, `POST /api/v1/notifications/read-all`, `GET/PATCH /api/v1/notification-preferences`
- `GET/POST /api/v1/reviews`, `GET /api/v1/reviews/mine`, `PATCH /api/v1/reviews/:id`, `POST /api/v1/reviews/:id/respond`, `POST /api/v1/reviews/:id/report`
- `GET/POST /api/v1/complaints`, `GET /api/v1/complaints/:id`, `POST /api/v1/complaints/:id/messages`

## Admin (`/api/v1/admin/*`, requires `admin` or `super_admin`)
- `GET /dashboard`, `/users`, `/users/:id`, `PATCH /users/:id/status`
- `GET /sellers/pending`, `POST /sellers/:id/approve`, `/reject`
- `GET/POST /categories`, `PATCH /categories/:id`
- `GET /listings`, `/listings/pending`, `POST /listings/:id/approve`, `/reject`, `/request-changes`, `/suspend`
- `GET /inventory`, `/purchase-requests`, `/orders`, `/payments`, `POST /payments/reconcile`
- `GET /commissions`, `/settlements`, `PATCH /settlements/:id`
- `GET /refunds`, `POST /refunds/:id/approve`, `/reject`
- `GET /advertisements`, `POST /advertisements/:id/approve`, `/reject`, `/pause`, `/expire-check`
- `GET /reviews`, `PATCH /reviews/:id`
- `GET /complaints`, `PATCH /complaints/:id`
- `GET /fraud-reports`, `PATCH /fraud-reports/:id`
- `GET/POST /announcements`
- `GET /reports?type=orders|commissions|settlements|listings|users|complaints` (CSV download)
- `GET/PATCH /settings`, `GET /audit-logs`
