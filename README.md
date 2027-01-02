# FarmConnect

**Connecting Farmers. Empowering Rural Trade.**

A full-stack Indian multi-vendor agricultural and livestock marketplace built with **React + TypeScript + Vite + Tailwind CSS** and **Python Flask + SQLAlchemy + Alembic + PostgreSQL/SQLite**.

> **Development Mode Notice:** Local development runs with **Mock SMS OTP** (`OTP_PROVIDER=mock`), **Email Verification Login** (`EMAIL_PROVIDER=mock` or live `smtp`), and **Mock Payment** (`PAYMENT_PROVIDER=mock`, `PAYMENT_MODE=mock`) providers. Live production payments (Cashfree Easy Split or Razorpay Route) and SMS OTP (MSG91) require merchant approval and production credentials. Production startup fails safely if mock providers or default secrets are configured.

## Key Features

- **Public Marketplace Website**: Hero search, category browsing, featured approved advertisements, dynamic animal/bird listings, multi-facet filtering, listing details with seller-provided health disclosures, FAQ, policies (Terms, Privacy, Refund, Cancellation, Animal Welfare), and multi-language switcher (English default, Telugu & Hindi scaffolds).
- **Buyer / Consumer Dashboard (`/buyer`)**: Overview KPIs from DB, marketplace explorer, wishlist, cart with availability revalidation, purchase requests & price negotiation counter-offers, mock checkout, order tracking, payments history, messaging, notifications, reviews, complaints, and profile (accessible from the top-right username).
- **Seller / Farmer Dashboard (`/seller`)**: Overview KPIs, 4-step listing creation wizard with image upload, listing management (submit/pause/resume), transaction-safe inventory management, incoming request acceptance & counter-offers, order fulfillment & handover confirmation, earnings charts, settlements ledger, featured advertisement requests, messaging, reviews, and farm profile + mock verification/payment onboarding.
- **Admin Dashboard (`/admin`)**: Real-time DB analytics & Recharts charts, user management & suspension, seller verification queue, category management, listing moderation & suspension, orders, payments & reconciliation, settlements, refunds, advertisement approvals & auto-expiry job, review moderation, complaints, fraud/welfare reports, announcements, CSV exports (formula-injection protected), platform settings, audit logs, and profile (`/admin/profile`).
- **Dual-Role Accounts**: One account can hold both Buyer and Seller roles with server-side RBAC switching (the sidebar role switcher is shown only for dual-role users). Normal users can never escalate to `admin` or `super_admin`.

## Quick Start & Run Commands

### 1. Database Setup (Choose One)

- **Option A — Local SQLite (default, zero setup):**
  Set in `backend/.env`:
  ```env
  DATABASE_URL=sqlite:///farmconnect_dev.db
  ```
  Tables (including `email_otp_requests`) and demo seed data are created automatically when you run `python run.py` (stored at `backend/instance/farmconnect_dev.db`).

- **Option B — Neon PostgreSQL (recommended for cloud):**
  1. Create a project at [console.neon.tech](https://console.neon.tech) and copy your connection string (`?sslmode=require`).
  2. Set it in `backend/.env`:
     ```env
     DATABASE_URL=postgresql://<user>:<password>@<endpoint>.neon.tech/<dbname>?sslmode=require
     ```
  3. Apply migrations and create tables:
     ```bash
     cd backend
     source .venv/bin/activate
     FLASK_APP=app:create_app flask db upgrade
     ```

- **Option C — Local PostgreSQL via Docker Compose:**
  ```bash
  docker compose up -d postgres
  ```
  *(Or run the full stack with `docker compose up --build`.)*

### 2. Backend Setup & Run

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env

# Run migrations (required for PostgreSQL/Neon)
FLASK_APP=app:create_app flask db upgrade

# Start the Flask backend server (auto-creates missing tables & seeds demo data in dev)
python run.py
```

Backend runs at `http://127.0.0.1:5000` (health check: `GET /api/v1/health`).

> **Environment Variables (`backend/.env`):**
> - **Email OTP (real SMTP):** Set `EMAIL_PROVIDER=smtp`, `EMAIL_FROM`, `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_USERNAME`, `SMTP_PASSWORD` (use a Gmail App Password), `SMTP_USE_TLS=true`. For local testing without SMTP, keep `EMAIL_PROVIDER=mock`.
> - **SMS OTP:** Keep `OTP_PROVIDER=mock` for local testing, or set `OTP_PROVIDER=msg91` with `MSG91_AUTH_KEY` and `MSG91_TEMPLATE_ID` for live SMS delivery.

### 3. Frontend Setup & Run

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173` (proxies `/api` to `http://127.0.0.1:5000`).

### 4. Production Frontend Build & Type Check

```bash
cd frontend
npm run typecheck
npm run build
```

### 5. Automated Backend Tests

```bash
cd backend
.venv/bin/python -m pytest -v
```

### 6. Full Stack with Docker Compose (PostgreSQL 16 + Flask + React/Nginx)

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

## Git & GitHub Commands

```bash
# Check current branch and modified files
git status
git branch -a

# View recent commits and changes
git log --oneline -n 10
git diff

# Create or switch to a branch
git checkout -b changes      # create new branch named "changes"
git checkout changes         # switch to existing branch "changes"
git checkout main            # switch to "main"

# Pull latest changes from GitHub
git pull origin main
git pull origin changes

# Stage, commit, and push to the "changes" branch
git add .
git commit -m "Describe your change"
git push -u origin changes

# Push using SSH directly (if HTTPS prompts for username/password)
git push git@github.com:nagalakshmi8374/PashuShala.git changes
git push git@github.com:nagalakshmi8374/PashuShala.git main

# Discard uncommitted changes to a specific file
git restore <file-path>
```

> **Security Note:** Never commit `backend/.env`, `*.db`, `backend/.venv/`, `frontend/node_modules/`, or `frontend/dist/` — they are already excluded by `.gitignore`. Always check `git status` before committing.

## Documentation Index

- [Architecture](docs/architecture.md)
- [Database Design](docs/database-design.md)
- [API Documentation](docs/api-documentation.md)
- [Business Rules & State Machines](docs/business-rules.md)
- [Payment Integration Guide](docs/payment-integration.md)
- [Deployment Guide](docs/deployment.md)
- [Feature Checklist](docs/feature-checklist.md)
- [Testing Report](docs/testing-report.md)
