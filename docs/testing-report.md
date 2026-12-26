# Automated Testing Report — FarmConnect

## Summary (Executed Locally)

| Check | Command | Result |
| --- | --- | --- |
| Frontend TypeScript check | `cd frontend && npx tsc --noEmit` | **PASS** (0 errors) |
| Frontend production build | `cd frontend && npm run build` | **PASS** (`dist/` built in 9.90s, 2141 modules) |
| Backend DB init & idempotent seed | `python -c "seed_database(); seed_database()"` | **PASS** (5 users, 9 categories, 10 listings, 2 ads, 1 demo order, 1 commission ₹5,000 / ₹45,000) |
| Alembic initial migration generation | `flask db migrate -m "Initial FarmConnect schema"` | **PASS** (`migrations/versions/a424d60c6007_initial_farmconnect_schema.py`) |
| Backend unit + integration + security tests | `cd backend && .venv/bin/python -m pytest -v` | **PASS — 22 passed in 17.68s** |

## Backend Test Coverage Breakdown (22/22 Passed)

### Unit Tests (`tests/unit/test_domain_unit.py` — 8/8 Passed)
- `test_commission_split_50k_exact`
- `test_commission_split_negotiated_57k`
- `test_commission_excludes_delivery_fee`
- `test_commission_decimal_rounding`
- `test_negative_amount_rejected`
- `test_proportional_full_refund`
- `test_proportional_partial_refund`
- `test_valid_and_invalid_state_transitions`

### Integration Tests (`tests/integration/test_marketplace_flows.py` — 9/9 Passed)
- `test_complete_50k_gir_cow_acceptance_scenario` (listing → admin approve → request → accept → double-book blocked → mock payment → ₹5k/₹45k split → handover → confirm receipt → review & duplicate review blocked → admin dashboard total ₹10k commission)
- `test_negotiated_price_scenario_60k_55k_57k` (₹5,700 fee / ₹51,300 seller share locked)
- `test_payment_failure_no_commission_and_retry` (zero commission, zero ₹500 fee on unpaid cancellation, inventory released back to active)
- `test_duplicate_webhook_idempotency` (invalid HMAC rejected 401; duplicate event_id ignored; exactly 1 commission & 1 settlement created)
- `test_refund_reverses_commission_and_settlement` (buyer cannot approve own refund 403; admin approval reverses ₹5,000 commission & adjusts ₹45,000 settlement)
- `test_advertisement_approval_and_auto_expiry`
- `test_fraud_report_and_listing_suspension`
- `test_otp_flow_and_role_security` (wrong OTP rejected, valid mock OTP verified, admin self-escalation blocked 403, dual-role seller activation allowed)
- `test_messaging_privacy_and_complaints` (unrelated user blocked 403, complaint submitted & resolved by admin)

### Security Tests (`tests/security/test_security.py` — 5/5 Passed)
- `test_production_config_fails_safely_without_live_secrets`
- `test_csv_formula_injection_neutralized`
- `test_unauthenticated_protected_endpoints_rejected`
- `test_cross_seller_idor_prevented`
- `test_security_headers_present`

## Defects Caught & Fixed During Testing
1. `paginate_query()` lacked optional `default_per_page` keyword argument → Fixed in `app/utils/pagination.py`.
2. `ORDER_TRANSITIONS["paid"]` did not allow direct handover transition to `fulfilled` → Added in `app/utils/state_machine.py`.
3. `REFUND_TRANSITIONS["requested"]` & `["under_review"]` did not allow direct transition to `processing` for admin approval → Added in `app/utils/state_machine.py`.
4. `admin_approve_ad()` compared SQLite offset-naive `ends_at` with UTC offset-aware `now` → Normalized to UTC in `app/routes/admin.py`.
5. Frontend relative import paths in `AnimalCard.tsx`, `DashboardLayout.tsx`, and missing `vite-env.d.ts` → Fixed and verified with `tsc --noEmit && npm run build`.

## Not Executed in This Environment
- Playwright headless browser E2E suite (no browser/Playwright E2E runner installed in project yet).
- Live PostgreSQL container (`docker compose up`) — Docker daemon is not installed in this sandbox; Alembic migration was generated cleanly against the full SQLAlchemy schema.
- Live Cashfree Easy Split / Razorpay Route / MSG91 OTP calls — require merchant approval and production credentials.
