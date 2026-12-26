# Feature Checklist — FarmConnect

Legend: ✅ Implemented & tested locally | 🟡 Mocked locally (live provider pending credentials/approval) | 📋 Planned enhancement

## Core Marketplace & Public Site
- ✅ Responsive agricultural landing page (`/`), search bar, categories, featured ads, FAQ, footer
- ✅ Real backend search & multi-facet filtering (`/marketplace`, `/animals`, `/birds`, `/categories/:slug`)
- ✅ Listing detail gallery, seller-provided health disclosure banner, reviews, report listing modal (`/listing/:id`)
- ✅ Policy & info pages (How It Works, About, Contact form, FAQ, Terms, Privacy, Refund, Cancellation, Animal Welfare)
- ✅ Translation-ready language switcher (English complete; Telugu & Hindi starter dictionaries)

## Authentication & RBAC
- ✅ Registration with role selection (`buyer`, `seller`, `both`) & policy consent
- ✅ Password login + forgot/reset password flow (PBKDF2 hashed passwords)
- 🟡 Mobile OTP login & verification (working local mock provider; live SMS OTP requires MSG91/Twilio credentials)
- ✅ Dual-role activation & server-verified role switcher (blocks self-escalation to `admin`)
- ✅ JWT Bearer + HttpOnly session cookie support, session revocation on logout, rate limiting

## Dashboards (Interconnected via shared Flask API & DB)
- ✅ Buyer Dashboard (`/buyer`): overview KPIs, explorer, wishlist, cart, purchase requests, negotiation acceptance, orders, payments, messages, notifications, reviews, complaints, profile
- ✅ Seller Dashboard (`/seller`): overview KPIs, 4-step listing wizard with image upload & live 10%/90% preview, listings table (submit/pause/resume), inventory, incoming requests & counter-offers, orders & fulfillment, earnings chart, settlements, featured ads, messages, reviews, notifications, farm profile
- ✅ Admin Dashboard (`/admin`): real DB analytics + Recharts charts, users & suspend/restore, seller verifications, categories, listing approvals & suspension, orders, payments & reconciliation, 10% commission ledger, settlements, settlement-aware refunds, ads + auto-expiry check, review moderation, complaints, fraud reports, announcements, CSV reports, settings, audit logs

## Transactions, Commission & Payments
- ✅ Exact fixed-precision `Decimal` math: 10% commission, 90% seller share, delivery fee excluded from commission
- ✅ Transaction-safe inventory reservation preventing double-booking
- ✅ Negotiation price locking (e.g., ₹60,000 → ₹55,000 → ₹57,000 → ₹5,700 fee / ₹51,300 seller share)
- 🟡 Mock Payment Provider (success, failure, cancel, timeout, HMAC webhooks, duplicate webhook idempotency, refunds, settlement tracking)
- 🟡 Cashfree Easy Split & Razorpay Route adapter stubs (require merchant approval & live credentials)
- ✅ Configurable ₹500 cancellation fee policy (zero fee on unpaid/failed/seller-caused cancellations; explicit consent required on eligible paid buyer cancellations)

## Visual Assets Note
- Generated photorealistic JPGs in `frontend/public/images/`: `hero-farm.jpg`, `gir-cow.jpg`, `murrah-buffalo.jpg`, `country-chicken.jpg`, `farm-duck.jpg`, `farm-birds.jpg`.
- Clean vector SVG illustrations provided as fallbacks for the remaining 4 slots (`sahiwal-cow.svg`, `osmanabadi-goat.svg`, `nellore-sheep.svg`, `marwari-horse.svg`) because image generation model quota was exhausted mid-batch.

## Known Limitations / Pending External Providers
- Live SMS OTP (`OTP_PROVIDER`) requires MSG91/Twilio credentials.
- Live split payments & KYC seller onboarding (`PAYMENT_PROVIDER`) require Cashfree Easy Split or Razorpay Route approval for livestock marketplaces.
- Live email/SMS delivery logs are mocked locally (`EMAIL_PROVIDER=mock`, `SMS_PROVIDER=mock`).
- Media uploads use local disk storage (`backend/uploads/`); configure S3/Cloudinary for ephemeral cloud hosts.
- Automated Playwright browser E2E script is not yet added; backend integration tests exercise the complete API workflows end-to-end.
