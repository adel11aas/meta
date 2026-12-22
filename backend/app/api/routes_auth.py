from datetime import datetime, timezone, timedelta
from collections import defaultdict, deque
import time

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.security import (
    verify_password, hash_password, needs_rehash, generate_session_token,
    hash_token, session_expiry, generate_csrf_token, validate_password_strength
)
from app.database.session import get_db
from app.models import User, UserSession, Role
from app.api.deps import get_current_user, get_current_session, get_user_permissions, require_csrf
from app.services.audit import log_audit

router = APIRouter(prefix="/auth", tags=["auth"])

# Simple in-memory login rate limiter (per IP). For multi-instance production use Redis.
_LOGIN_ATTEMPTS: dict[str, deque] = defaultdict(deque)
_LOGIN_WINDOW_SECONDS = 60
_LOGIN_MAX_ATTEMPTS = 10


def _check_login_rate_limit(ip: str) -> None:
    now = time.time()
    q = _LOGIN_ATTEMPTS[ip]
    while q and now - q[0] > _LOGIN_WINDOW_SECONDS:
        q.popleft()
    if len(q) >= _LOGIN_MAX_ATTEMPTS:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many login attempts. Please try again later.")
    q.append(now)


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    ok: bool
    user: dict
    csrf_token: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


def serialize_user(user: User) -> dict:
    return {
        "id": str(user.id),
        "email": user.email,
        "name": user.name,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "mfa_enabled": user.mfa_enabled,
        "roles": [{"id": str(r.id), "name": r.name} for r in user.roles],
        "permissions": sorted(list(get_user_permissions(user))),
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
    }


def _set_session_cookie(response: Response, token: str):
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.SESSION_SECURE,
        samesite=settings.SESSION_SAMESITE.lower(),
        max_age=settings.SESSION_TTL_HOURS * 3600,
        path="/",
    )


def _clear_session_cookie(response: Response):
    response.delete_cookie(key=settings.SESSION_COOKIE_NAME, path="/")


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "unknown")
    if ip and "," in ip:
        ip = ip.split(",")[0].strip()
    _check_login_rate_limit(ip)

    email = payload.email.lower().strip()
    user = (
        db.query(User)
        .options(joinedload(User.roles).joinedload(Role.permissions))
        .filter(User.email == email)
        .first()
    )

    # Mitigate user enumeration/timing: always perform a password verification.
    dummy_hash = "$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHQ$RdescudvJCsgt3ub+b+dWRWJTmaaJObG"
    password_ok = verify_password(payload.password, user.password_hash if user else dummy_hash)

    if not user or not user.is_active or user.is_archived or not password_ok:
        if user and user.is_active and not user.is_archived and not password_ok:
            now = datetime.now(timezone.utc)
            user.failed_login_count = (user.failed_login_count or 0) + 1
            if user.failed_login_count >= 10:
                user.locked_until = now + timedelta(minutes=15)
                user.failed_login_count = 0
            db.add(user)
            log_audit(db, user_id=user.id, action="login_failed", entity_type="user", entity_id=str(user.id),
                      result="failure", request=request, metadata={"reason": "bad_password"})
            db.commit()
        else:
            log_audit(db, user_id=user.id if user else None, action="login_failed", entity_type="user",
                      entity_id=str(user.id) if user else email, result="failure", request=request,
                      metadata={"reason": "invalid_credentials_or_inactive"})
            db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    now = datetime.now(timezone.utc)
    if user.locked_until and user.locked_until > now:
        raise HTTPException(status_code=status.HTTP_423_LOCKED, detail="Account temporarily locked. Try again later.")

    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(payload.password)

    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = now

    token = generate_session_token()
    session = UserSession(
        user_id=user.id,
        token_hash=hash_token(token),
        csrf_token=generate_csrf_token(),
        expires_at=session_expiry(),
        ip_address=request.client.host if request.client else None,
        user_agent=(request.headers.get("user-agent") or "")[:512],
    )
    db.add(session)
    db.add(user)
    log_audit(db, user_id=user.id, action="login", entity_type="user", entity_id=str(user.id), request=request)
    db.commit()
    db.refresh(session)

    _set_session_cookie(response, token)
    user = db.query(User).options(joinedload(User.roles).joinedload(Role.permissions)).filter(User.id == user.id).first()
    return {"ok": True, "user": serialize_user(user), "csrf_token": session.csrf_token}


@router.post("/logout", dependencies=[Depends(require_csrf)])
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    session = get_current_session(request, db)
    if session:
        session.revoked_at = datetime.now(timezone.utc)
        db.add(session)
        log_audit(db, user_id=session.user_id, action="logout", entity_type="user", entity_id=str(session.user_id), request=request)
        db.commit()
    _clear_session_cookie(response)
    return {"ok": True}


@router.get("/me")
def me(request: Request, db: Session = Depends(get_db)):
    session = get_current_session(request, db)
    if not session or not session.user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    user = db.query(User).options(joinedload(User.roles).joinedload(Role.permissions)).filter(User.id == session.user_id).first()
    if not user or not user.is_active or user.is_archived:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return {"user": serialize_user(user), "csrf_token": session.csrf_token}


@router.post("/change-password", dependencies=[Depends(require_csrf)])
def change_password(payload: ChangePasswordRequest, request: Request, response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    err = validate_password_strength(payload.new_password)
    if err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err)
    user.password_hash = hash_password(payload.new_password)
    # revoke other sessions
    sessions = db.query(UserSession).filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None)).all()
    for s in sessions:
        s.revoked_at = datetime.now(timezone.utc)
        db.add(s)
    # create a fresh session
    token = generate_session_token()
    new_session = UserSession(
        user_id=user.id,
        token_hash=hash_token(token),
        csrf_token=generate_csrf_token(),
        expires_at=session_expiry(),
        ip_address=request.client.host if request.client else None,
        user_agent=(request.headers.get("user-agent") or "")[:512],
    )
    db.add(user)
    db.add(new_session)
    log_audit(db, user_id=user.id, action="password_changed", entity_type="user", entity_id=str(user.id), request=request)
    db.commit()
    _set_session_cookie(response, token)
    return {"ok": True, "csrf_token": new_session.csrf_token}


@router.get("/sessions")
def list_my_sessions(request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    sessions = (
        db.query(UserSession)
        .filter(UserSession.user_id == user.id)
        .order_by(UserSession.created_at.desc())
        .limit(50)
        .all()
    )
    current = get_current_session(request, db)
    return [
        {
            "id": str(s.id),
            "created_at": s.created_at.isoformat(),
            "expires_at": s.expires_at.isoformat(),
            "revoked_at": s.revoked_at.isoformat() if s.revoked_at else None,
            "ip_address": s.ip_address,
            "user_agent": s.user_agent,
            "is_current": current.id == s.id if current else False,
        }
        for s in sessions
    ]


@router.post("/sessions/revoke-all", dependencies=[Depends(require_csrf)])
def revoke_all_sessions(request: Request, response: Response, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    sessions = db.query(UserSession).filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None)).all()
    for s in sessions:
        s.revoked_at = datetime.now(timezone.utc)
        db.add(s)
    log_audit(db, user_id=user.id, action="sessions_revoked_all", entity_type="user", entity_id=str(user.id), request=request)
    db.commit()
    _clear_session_cookie(response)
    return {"ok": True}
