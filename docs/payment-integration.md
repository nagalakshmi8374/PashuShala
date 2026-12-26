# Payment Integration Guide — FarmConnect

## Current Implementation Status

| Provider | Status | Mode |
| --- | --- | --- |
| `MockPaymentProvider` | **Fully implemented & tested** | Local dev/test only (`PAYMENT_MODE=mock`) |
| `CashfreeEasySplitAdapter` | Adapter interface stubbed | Pending merchant approval, livestock eligibility check & credentials |
| `RazorpayRouteAdapter` | Adapter interface stubbed | Pending Route eligibility & credentials |

## Mock Capabilities

- Server-side payment order creation with exact locked order amount
- Outcome simulation: `success`, `failure`, `cancelled`, `timeout`
- HMAC-SHA256 signed webhook verification (`X-FarmConnect-Signature`)
- Idempotent webhook deduplication via unique `payment_events.event_id`
- Automatic 10% commission and 90% seller settlement record creation (guarded by unique constraints on `order_id` and `payment_id`)
- Proportional full/partial refund reversal adjusting both `commissions` and `settlements`
- Explicit `DEVELOPMENT / TEST PAYMENT MODE` banners across UI and API responses

## Pre-Production Checklist (Required Before Live Payments)

1. Confirm marketplace & live-animal category eligibility directly with Cashfree Easy Split (or Razorpay Route).
2. Complete KYC, seller onboarding API integration, and payout settlement testing in provider sandbox.
3. Verify refund reversal behavior after seller settlement has already occurred.
4. Set `APP_ENV=production`, `PAYMENT_PROVIDER=cashfree_easy_split` (or `razorpay_route`), `PAYMENT_MODE=live`, `PAYMENT_CLIENT_ID`, `PAYMENT_CLIENT_SECRET`, and `PAYMENT_WEBHOOK_SECRET`.
5. Production config (`ProductionConfig.validate()`) intentionally blocks startup if `mock` mode is active.
