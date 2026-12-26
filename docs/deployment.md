# Deployment Guide — FarmConnect

## Environment Variables

Copy `.env.example` and configure strong random values for:
- `SECRET_KEY`, `JWT_SECRET_KEY`
- `DATABASE_URL` (Neon PostgreSQL / managed PostgreSQL 15+)
- `FRONTEND_URL`, `BACKEND_URL`, `CORS_ALLOWED_ORIGINS`
- `SESSION_COOKIE_SECURE=true` (behind HTTPS)
- `OTP_PROVIDER`, `OTP_PROVIDER_KEY` (non-mock in production)
- `PAYMENT_PROVIDER`, `PAYMENT_MODE`, `PAYMENT_CLIENT_ID`, `PAYMENT_CLIENT_SECRET`, `PAYMENT_WEBHOOK_SECRET`
- `STORAGE_PROVIDER`, `STORAGE_BUCKET` (recommended S3 / Cloudinary for persistent media across restarts)
- `ALLOW_DEV_SEED=false`

## Docker Compose

```bash
docker compose up --build -d
```

- PostgreSQL 16 runs with healthcheck on port `5432`
- Flask backend runs under Gunicorn on port `5000`
- React Vite bundle served via Nginx on port `5173` (proxying `/api` to backend)

## Database Backups & Recovery

- Enable automated daily Neon PostgreSQL point-in-time recovery (PITR) or `pg_dump` cron backups.
- Test restoring a dump to staging before every major release.
- Never delete historical rows in `orders`, `payments`, `commissions`, `settlements`, or `audit_logs`.
