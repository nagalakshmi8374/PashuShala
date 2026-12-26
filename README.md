# FarmConnect

**Connecting Farmers. Empowering Rural Trade.**

A full-stack Indian multi-vendor agricultural and livestock marketplace built with **React + TypeScript + Vite + Tailwind CSS** and **Python Flask + SQLAlchemy + Alembic + PostgreSQL/SQLite**.

> **Development Mode Notice:** Local development runs with clearly labeled **Mock OTP** (`OTP_PROVIDER=mock`) and **Mock Payment** (`PAYMENT_PROVIDER=mock`, `PAYMENT_MODE=mock`) providers. Live production payments (Cashfree Easy Split or Razorpay Route) and SMS OTP require merchant approval, livestock-category verification, and production credentials. Production startup fails safely if mock providers or default secrets are configured.

## Key Features

- **Public Marketplace Website**: Hero search, category browsing, featured approved advertisements, dynamic animal/bird listings, multi-facet filtering, listing details with seller-provided health disclosures, FAQ, policies (Terms, Privacy, Refund, Cancellation, Animal Welfare), and multi-language switcher (English default, Telugu & Hindi scaffolds).
- **Buyer / Consumer Dashboard (`/buyer`)**: Overview KPIs from DB, marketplace explorer, wishlist, cart with availability revalidation, purchase requests & price negotiation counter-offers, mock checkout, order tracking, payments history, messaging, notifications, reviews, complaints, and profile.
- **Seller / Farmer Dashboard (`/seller`)**: Overview KPIs, 4-step listing creation wizard with image upload & live 10%/90% commission preview, listing management (submit/pause/resume), transaction-safe inventory management, incoming request acceptance & counter-offers, order fulfillment & handover confirmation, earnings charts, settlements ledger, featured advertisement requests, messaging, reviews, and farm profile + mock verification/payment onboarding.
- **Admin Dashboard (`/admin`)**: Real-time DB analytics & Recharts charts, user management & suspension, seller verification queue, category management, listing moderation & suspension, orders, payments & reconciliation, 10% commission ledger, settlements, settlement-aware refunds with commission reversal, advertisement approvals & auto-expiry job, review moderation, complaints, fraud/welfare reports, announcements, CSV exports (formula-injection protected), platform settings, and audit logs.
- **Dual-Role Accounts**: One account can activate both Buyer and Seller roles with server-side RBAC switching. Normal users can never escalate to `admin` or `super_admin`.

## Quick Start Commands

### 1. Backend Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env

# Run database migrations (PostgreSQL or SQLite)
FLASK_APP=app:create_app flask db upgrade

# Run development server (auto-creates tables & seeds demo data in dev mode)
python run.py
```

Backend runs at `http://localhost:5000` (health check: `GET /api/v1/health`).

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173` (proxies `/api` to `http://127.0.0.1:5000`).

### 3. Production Frontend Build & Type Check

```bash
cd frontend
npx tsc --noEmit
npm run build
```

### 4. Automated Backend Tests

```bash
cd backend
.venv/bin/python -m pytest -v
```

### 5. Docker Compose (PostgreSQL 16 + Flask + React/Nginx)

```bash
docker compose up --build
```

## Development Demo Accounts

All seeded accounts use password: `FarmConnect@2026` (development-only, flagged `is_demo_data=True`):

| Role | Email | Mobile | Notes |
| --- | --- | --- | --- |
| Buyer | `buyer@farmconnect.demo` | `9876543210` | Has demo ₹50k completed order & ₹57k counter-offer |
| Seller | `seller@farmconnect.demo` | `9876543211` | Verified demo seller (Sri Lakshmi Dairy Farm) |
| Dual Role | `dual@farmconnect.demo` | `9876543212` | Both Buyer & Seller roles activated |
| Seller (Pending) | `seller2@farmconnect.demo` | `9876543213` | Pending verification record for Admin queue |
| Admin / Super Admin | `admin@farmconnect.demo` | `9876543200` | Full moderation & financial dashboard |

## Documentation Index

- [Architecture](docs/architecture.md)
- [Database Design](docs/database-design.md)
- [API Documentation](docs/api-documentation.md)
- [Business Rules & State Machines](docs/business-rules.md)
- [Payment Integration Guide](docs/payment-integration.md)
- [Deployment Guide](docs/deployment.md)
- [Feature Checklist](docs/feature-checklist.md)
- [Testing Report](docs/testing-report.md)
