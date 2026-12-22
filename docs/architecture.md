# Architecture

## Overview

ADEL WARZONE INTELLIGENCE is a monorepo with a Next.js frontend and a FastAPI backend sharing a PostgreSQL database.

- **Frontend (`frontend/`)**: public Warzone intelligence site + Admin Control Center (`/admin/*`).
- **Backend (`backend/`)**: versioned REST API (`/api/v1`), authentication, RBAC, business logic, uploads, import/export, sync jobs.
- **Database**: PostgreSQL for primary data, Redis available for caching/background coordination.

## Runtime flow

1. Public users browse Next.js pages.
2. Next.js server components fetch published content from `GET /api/v1/public/*`.
3. Admin users log in via `POST /api/v1/auth/login` (session cookie).
4. Admin UI calls `/api/v1/admin/*` endpoints with credentials + CSRF token.
5. Backend validates session, RBAC permission, and input; writes to PostgreSQL; records audit logs.
6. Public pages read published records from DB (no redeploy needed).

## Backend layers

- `app/api/` - FastAPI routers and dependencies (auth, RBAC, CSRF)
- `app/models/` - SQLAlchemy models
- `app/schemas/` - (can be expanded) Pydantic schemas; routes currently define request models near endpoints
- `app/services/` - cross-cutting services (audit)
- `app/database/` - engine/session/base
- `app/core/` - config and security primitives
- `app/integrations/` - external provider adapters (sync providers)
- `migrations/` - Alembic migrations

## Security model

- Session-based auth with random token; only SHA-256 hash stored in DB.
- HTTP-only cookie for session token.
- CSRF token bound to session; required for mutating admin requests.
- Argon2 password hashing.
- RBAC roles/permissions enforced by backend dependency.
- Audit logs for important actions.

## Data integrity

- Foreign keys and unique constraints.
- Versioned weapon stats (`weapon_statistics.is_current` + historical rows).
- Meta history table for ranking changes.
- Import skips duplicates (no silent overwrite) and runs in transaction.
- Destructive actions require confirmation in UI; backend uses archive where references exist.
