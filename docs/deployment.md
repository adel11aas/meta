# Deployment

## Docker (recommended)

1. Copy `.env.example` to `.env` and set production values:
   - strong `APP_SECRET_KEY`
   - strong DB password
   - strong `SUPER_ADMIN_PASSWORD`
   - `APP_ENV=production`, `APP_DEBUG=false`
   - `SESSION_SECURE=true` behind HTTPS
   - `FRONTEND_URL` / `BACKEND_URL` to real domains
2. Build and start:
   ```bash
   docker compose up -d --build
   ```
3. Run migrations (recommended for production):
   ```bash
   docker compose exec backend alembic upgrade head
   ```
4. Put a reverse proxy (Nginx/Caddy/Traefik) in front with HTTPS.

## Health check

- Backend: `GET /api/v1/health`

## Backups

- PostgreSQL: schedule `pg_dump` backups and store off-host.
- Uploads: back up the uploads volume (`backend_uploads`) or S3 bucket.
- Test restore regularly.

## Production hardening checklist

- HTTPS only, `SESSION_SECURE=true`
- Strong secrets managed by secret manager / env injection
- Restrict CORS origins to real frontend domain
- Add rate limiting at app/proxy layer
- Configure centralized logging/monitoring
- Run backend with multiple workers behind reverse proxy
- Use Alembic migrations (disable auto-create in production)
- Configure S3-compatible storage for media
- Regular DB backups and restore drills
