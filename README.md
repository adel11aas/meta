# ADEL WARZONE INTELLIGENCE

Full-stack gaming intelligence platform for Call of Duty: Warzone, with a public intelligence website and a secure Admin Control Center.

## What is included

- **Public website (Next.js)**: home, weapons directory, weapon detail pages, meta rankings, loadouts, pro players, news/patches, search, weapon comparison.
- **Admin Control Center (Next.js)**: dashboard, weapon CRUD, attachment CRUD, versioned weapon stats, loadouts, meta rankings, players, news/patches, media library, submissions review, audit logs, sync/import/export, settings.
- **Backend (FastAPI)**: REST API (`/api/v1`), session auth (HTTP-only cookie), Argon2 password hashing, RBAC permissions, audit logging, import/export, sync job management, file uploads.
- **Database (PostgreSQL + SQLAlchemy + Alembic)**: normalized schema for users/roles/permissions, weapons/attachments/stats, loadouts, meta/history, players/teams/settings, news/patches, media, submissions, sync/import/audit/notifications/settings.
- **Docker**: `docker-compose.yml` for Postgres, Redis, backend, frontend.

> Note: External data sync is implemented as a **safe provider interface**. It only runs against a configured, authorized provider (`SYNC_PROVIDER_BASE_URL`). No unauthorized scraping/bypass is included. When no provider is configured, sync jobs are recorded as no-op with a clear report.

## Stack

- Frontend: Next.js (App Router), TypeScript, React, Tailwind CSS, Lucide icons
- Backend: Python FastAPI, SQLAlchemy, Pydantic, Alembic
- DB: PostgreSQL (Redis included for caching/worker coordination)
- Auth: Session-based (HTTP-only cookie) + CSRF token for mutating admin requests, Argon2id hashing, RBAC
- Storage: Local uploads in dev (S3-compatible config supported by settings)

## Quick start (Docker)

1. Copy env file:
   ```bash
   cp .env.example .env
   ```
2. Edit `.env` and set strong secrets (at minimum `APP_SECRET_KEY`, `POSTGRES_PASSWORD`, `SUPER_ADMIN_PASSWORD`).
3. Start:
   ```bash
   docker compose up --build
   ```
4. Open:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000/api/v1/health
   - Admin: http://localhost:3000/admin/login

On startup the backend creates tables (dev bootstrap) and seeds default roles/permissions, a super admin user (from env), default game/categories/slots, and default settings.

## Local development (without Docker)

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
# set DATABASE_URL to a running Postgres
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1` for the frontend.

## Database migrations (Alembic)

Alembic is configured in `backend/alembic.ini` and `backend/migrations/`.

```bash
cd backend
alembic revision --autogenerate -m "initial"
alembic upgrade head
```

The app also runs `Base.metadata.create_all()` on startup for developer convenience; use Alembic migrations for production schema control.

## Default admin access

Configured via `.env`:
- `SUPER_ADMIN_EMAIL`
- `SUPER_ADMIN_PASSWORD`
- `SUPER_ADMIN_NAME`

Change these before any real deployment.

## RBAC roles (seeded)

- `super_admin` (full access)
- `administrator` (content + operations)
- `editor` (create/edit content)
- `data_analyst` (stats/meta analysis, export)
- `moderator` (submissions review)

Permissions are enforced by backend dependencies on protected endpoints.

## Key API groups

Base: `/api/v1`

- `/auth/*` (login/logout/me/sessions/password)
- `/public/*` (home, weapons, attachments, loadouts, meta, players, news, search, compare)
- `/admin/*` (dashboard, weapons, attachments, stats, loadouts, meta, players, news, media, submissions, audit, settings, sync, import/export, users/roles)

## Import/Export

- Export: `GET /api/v1/admin/export/{weapons|attachments}?format=json|csv`
- Import: `POST /api/v1/admin/import/{weapons|attachments}` (multipart file, CSV or JSON)
  - Validates rows
  - Skips duplicates (no silent overwrite)
  - Returns an import report with errors/preview

## Sync

- Sources: `GET/POST /api/v1/admin/sync/sources`
- Jobs: `GET /api/v1/admin/sync/jobs`
- Trigger: `POST /api/v1/admin/sync/trigger`

The sync runner is safe by default: it logs jobs and only uses configured authorized provider settings. Implement a provider adapter in `backend/app/integrations/` for a specific authorized data source.

## Security notes

- Passwords hashed with Argon2.
- Session token stored as hash in DB; raw token in HTTP-only cookie.
- CSRF token required for mutating admin requests (`X-CSRF-Token`).
- RBAC enforced on backend.
- Audit logs record important admin actions.
- File uploads restricted to image MIME types and size-limited.
- Do not expose secrets to frontend. Use environment variables.

## Project structure

See `docs/` for architecture and API notes. Main layout:

```text
adel-warzone-intelligence/
  frontend/                  # Next.js app (public + admin)
  backend/                   # FastAPI app, models, API, migrations
  infrastructure/docker/     # Dockerfiles
  docs/                      # Documentation
  docker-compose.yml
  .env.example
```

## Acceptance checklist (core)

- Admin login works (seeded super admin)
- RBAC enforced on protected endpoints
- Weapons/attachments/loadouts/news CRUD via API + admin UI
- Versioned weapon stats (current/history preserved)
- Meta rankings publishable and shown on public site
- Player profiles/settings manageable
- Media upload + library
- Import/export for weapons/attachments
- Sync job management (safe interface)
- Audit logs recorded
- Public pages render published DB content

## Limitations / next production steps

- Add full Alembic-generated initial migration in your target environment.
- Add richer admin editors for loadout attachment slot selection and player settings forms.
- Add background worker (Celery/RQ/Arq) for scheduled sync/publishing.
- Add MFA TOTP flow, email verification, and password reset emails.
- Add comprehensive automated test suite (pytest + Playwright) and CI.
- Configure S3 storage adapter and CDN for production media.
- Add rate limiting middleware (SlowAPI) globally and WAF/reverse-proxy hardening.
- Connect to an authorized Warzone data provider via a dedicated adapter (credentials required).
