# Security

## Implemented controls

- **Authentication**: session-based auth with HTTP-only cookie (`adel_session` by default).
- **Session storage**: only token hash is stored in DB; sessions can be revoked.
- **Passwords**: Argon2 hashing via `argon2-cffi`/passlib.
- **RBAC**: roles + permissions enforced in backend dependencies (`require_permissions`).
- **CSRF**: mutating admin requests require `X-CSRF-Token` matching the server-side session CSRF token.
- **Audit logging**: important admin actions recorded in `audit_logs` (who, action, entity, before/after, IP, result).
- **Input validation**: Pydantic request models + basic server-side checks.
- **Upload safety**: image MIME allowlist, size limit, safe filename generation, stored outside source paths.
- **SQL injection protection**: SQLAlchemy ORM parameterized queries.
- **Account lockout**: temporary lock after repeated failed logins.

## Operational requirements

- Set strong `APP_SECRET_KEY` and admin password before deployment.
- Use HTTPS in production and set `SESSION_SECURE=true`.
- Restrict CORS to trusted frontend origins.
- Keep secrets in environment/secret manager; never commit `.env`.
- Configure rate limiting at reverse proxy (and/or extend SlowAPI middleware).
- Enable DB backups and restore testing.
- Review and limit admin permissions by role.

## MFA / advanced hardening (next steps)

- Add TOTP enrollment/verification flow (fields are present in user model).
- Add email verification and password reset tokens.
- Add CSP/security headers at reverse proxy.
- Add object storage scanning and signed URLs for private assets.
- Add full security test suite and dependency scanning in CI.
