# Database

PostgreSQL is the primary datastore. SQLAlchemy models are in `backend/app/models/`.

## Main tables

### Auth/RBAC
- `users` - accounts (Argon2 password hash, lockout/MFA fields)
- `roles` - role definitions
- `permissions` - permission codes
- `role_permissions` - role-permission mapping
- `user_roles` - user-role mapping
- `sessions` - server-side sessions (hashed token, CSRF token, expiry, revocation)

### Core content
- `games`, `game_versions`, `seasons`
- `weapon_categories`, `weapons`
- `attachment_slots`, `attachments`, `weapon_compatibility`
- `statistic_versions`, `weapon_statistics` (versioned; `is_current` marks active record, history preserved)
- `patches`

### Loadouts & meta
- `perks`, `equipment`
- `loadouts`, `loadout_attachments`
- `meta_rankings` (current/draft/published)
- `meta_history` (historical ranking snapshots)

### Players
- `teams`, `players`, `player_settings`

### News/media/community
- `news_categories`, `news`
- `media`
- `submissions`

### Operations
- `data_sources`, `sync_jobs`, `sync_logs`
- `import_jobs`
- `audit_logs`
- `system_settings`
- `notifications`

## Notes

- Timestamps: `created_at`, `updated_at` on most tables.
- Soft delete/archive: `is_archived`, `archived_at` where appropriate.
- Publish workflow: `status` + `published_at` on publishable entities.
- Important actions are written to `audit_logs`.
- Use Alembic migrations for production schema changes.
