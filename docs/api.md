# API (v1)

Base URL: `/api/v1`

## Auth
- `POST /auth/login` - login (sets session cookie)
- `POST /auth/logout` - logout
- `GET /auth/me` - current user + CSRF token
- `POST /auth/change-password` - change password
- `GET /auth/sessions` - list sessions
- `POST /auth/sessions/revoke-all` - revoke all sessions

## Public
- `GET /public/home`
- `GET /public/categories`
- `GET /public/weapons` (q, category, game, season, tier, sort, page, page_size)
- `GET /public/weapons/{slug}`
- `GET /public/attachments`
- `GET /public/attachment-slots`
- `GET /public/loadouts`
- `GET /public/loadouts/{slug}`
- `GET /public/meta`
- `GET /public/players`
- `GET /public/players/{slug}`
- `GET /public/news`
- `GET /public/news/{slug}`
- `GET /public/patches`
- `GET /public/search?q=`
- `GET /public/compare?ids=slug1,slug2`

## Admin (auth + permission required; mutating requires `X-CSRF-Token`)
- `GET /admin/dashboard`
- Categories: `GET/POST/PUT/DELETE /admin/categories`
- Games/Seasons: `GET/POST /admin/games`, `GET/POST /admin/seasons`
- Weapons: `GET/POST/PUT/DELETE /admin/weapons`, `POST /admin/weapons/{id}/publish|unpublish|archive|restore|duplicate`, `POST /admin/weapons/bulk`
- Attachments: `GET/POST/PUT/DELETE /admin/attachments`, archive/restore
- Slots: `GET/POST /admin/attachment-slots`
- Stats: `GET/POST/PUT/DELETE /admin/stats`
- Loadouts: `GET/POST/PUT/DELETE /admin/loadouts`
- Meta: `GET/POST/PUT /admin/meta`, `POST /admin/meta/{id}/publish`, `GET /admin/meta/history/{weapon_id}`
- Teams/Players: `GET/POST /admin/teams`, `GET/POST/PUT/DELETE /admin/players`, `POST /admin/player-settings`
- News/Patches: `GET/POST/PUT/DELETE /admin/news`, `GET/POST /admin/news-categories`, `GET/POST /admin/patches`
- Media: `GET /admin/media`, `POST /admin/media/upload`, `DELETE /admin/media/{id}`
- Submissions: `POST /admin/submissions` (auth user), `GET /admin/submissions`, `POST /admin/submissions/{id}/review`
- Audit: `GET /admin/audit-logs`
- Users/Roles: `GET/POST /admin/users`, `GET /admin/roles`
- Settings: `GET/PUT /admin/settings`
- Notifications: `GET /admin/notifications`, `POST /admin/notifications/{id}/read`
- Import/Export: `GET /admin/export/{entity}?format=csv|json`, `POST /admin/import/{entity}`
- Sync: `GET/POST /admin/sync/sources`, `GET /admin/sync/jobs`, `POST /admin/sync/trigger`

## Response conventions

- Paginated endpoints return: `{ items, total, page, page_size, pages }`.
- Errors return FastAPI standard `{ "detail": "..." }`.
- Auth uses HTTP-only cookie; CSRF token is returned by `/auth/login` and `/auth/me`.
