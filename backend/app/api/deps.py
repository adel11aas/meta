from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.security import hash_token
from app.database.session import get_db
from app.models import User, UserSession, Role


def get_current_session(request: Request, db: Session = Depends(get_db)) -> Optional[UserSession]:
    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not token:
        return None
    token_hash = hash_token(token)
    session = (
        db.query(UserSession)
        .options(joinedload(UserSession.user).joinedload(User.roles).joinedload(Role.permissions))
        .filter(UserSession.token_hash == token_hash, UserSession.revoked_at.is_(None))
        .first()
    )
    if not session:
        return None
    if session.expires_at < datetime.now(timezone.utc):
        session.revoked_at = datetime.now(timezone.utc)
        db.add(session)
        db.commit()
        return None
    return session


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    session = get_current_session(request, db)
    if not session or not session.user or not session.user.is_active or session.user.is_archived:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return session.user


def get_optional_user(request: Request, db: Session = Depends(get_db)) -> Optional[User]:
    session = get_current_session(request, db)
    if not session or not session.user or not session.user.is_active:
        return None
    return session.user


def get_user_permissions(user: User) -> set[str]:
    perms: set[str] = set()
    for role in user.roles:
        for p in role.permissions:
            perms.add(p.code)
    # super_admin shortcut
    if any(r.name == "super_admin" for r in user.roles):
        perms.add("*")
    return perms


def require_permissions(*codes: str):
    def dependency(user: User = Depends(get_current_user)):
        perms = get_user_permissions(user)
        if "*" in perms:
            return user
        missing = [c for c in codes if c not in perms]
        if missing:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Missing permissions: {', '.join(missing)}")
        return user
    return dependency


def require_roles(*role_names: str):
    def dependency(user: User = Depends(get_current_user)):
        names = {r.name for r in user.roles}
        if "super_admin" in names:
            return user
        if not names.intersection(set(role_names)):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
        return user
    return dependency


def require_csrf(request: Request, db: Session = Depends(get_db)):
    # Only enforce for unsafe methods
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return True
    session = get_current_session(request, db)
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    header = request.headers.get("X-CSRF-Token") or request.headers.get("x-csrf-token")
    if not header or header != session.csrf_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid CSRF token")
    return True
