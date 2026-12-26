# Architecture Overview — FarmConnect

FarmConnect is structured as a clean **modular monolith** optimized for reliability, transactional integrity, and straightforward scaling from MVP to multi-state deployment.

## High-Level Layers

1. **Frontend (`frontend/`)** — React 18 + TypeScript + Vite + Tailwind CSS
   - Public marketplace & policy pages
   - Shared authentication (Password + Mock OTP, role switcher, dual-role activation)
   - Three interconnected role-guarded dashboards: Buyer (`/buyer`), Seller (`/seller`), Admin (`/admin`)
   - Server state via TanStack Query; HTTP layer via Axios with JWT bearer + HttpOnly cookie support
   - Accessible native `<dialog>` modals, container-query responsive tables, high-contrast focus states

2. **Backend (`backend/`)** — Python 3.10+ / Flask 3.1 REST API (`/api/v1`)
   - Blueprints grouped by domain: `auth`, `profile`, `categories`, `listings`, `buyer`, `seller`, `orders`, `payments`, `advertisements`, `communication`, `feedback`, `admin`, `public`
   - Centralized domain service (`app/services/domain.py`) for atomic inventory locking, order creation, payment finalization, 10% commission calculation, settlement allocation, refund reversal, and advertisement expiry
   - Provider abstractions (`app/providers/`): OTP, Email, SMS, Storage, Payment Gateway (Mock implemented; Cashfree Easy Split & Razorpay Route adapter interfaces ready for approval/credentials)
   - Centralized state machine validation (`app/utils/state_machine.py`)
   - Exact fixed-precision `Decimal` monetary math (`app/utils/money.py`) — zero floating-point arithmetic for financial records

3. **Database (`PostgreSQL` / local `SQLite` dev fallback)**
   - Normalized SQLAlchemy 2.0 ORM schema with foreign keys, unique constraints, check constraints, and Alembic migrations (`backend/migrations/versions/`)
   - Historical snapshots on `order_items`, `commissions`, and `settlements` preserve accounting accuracy even if listings or accounts change later.
