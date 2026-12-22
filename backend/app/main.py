import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import engine, Base, SessionLocal
from app.api.routes_auth import router as auth_router
from app.api.routes_public import router as public_router
from app.api.routes_admin import router as admin_router
from app.models import (
    Role, Permission, RolePermission, User, WeaponCategory, Game, Season, AttachmentSlot, SystemSetting
)
from app.core.security import hash_password


DEFAULT_PERMISSIONS = [
    # dashboard
    "dashboard:view",
    # weapons
    "weapons:read","weapons:create","weapons:update","weapons:delete","weapons:publish",
    # attachments
    "attachments:read","attachments:create","attachments:update","attachments:delete",
    # stats
    "stats:read","stats:create","stats:update","stats:delete",
    # loadouts
    "loadouts:read","loadouts:create","loadouts:update","loadouts:delete","loadouts:publish",
    # meta
    "meta:read","meta:create","meta:update","meta:publish",
    # players
    "players:read","players:create","players:update","players:delete",
    # news
    "news:read","news:create","news:update","news:delete","news:publish",
    # media
    "media:read","media:create","media:delete",
    # submissions
    "submissions:read","submissions:review",
    # users/roles
    "users:read","users:create","users:update","users:delete",
    "roles:read","roles:update",
    # system
    "settings:read","settings:update",
    "audit:read",
    "sync:read","sync:run",
    "import:run","export:run",
]

ROLE_DEFS = {
    "super_admin": {"description": "Full system access", "permissions": ["*"]},
    "administrator": {"description": "Manage content and operations", "permissions": [
        "dashboard:view","weapons:read","weapons:create","weapons:update","weapons:delete","weapons:publish",
        "attachments:read","attachments:create","attachments:update","attachments:delete",
        "stats:read","stats:create","stats:update","stats:delete",
        "loadouts:read","loadouts:create","loadouts:update","loadouts:delete","loadouts:publish",
        "meta:read","meta:create","meta:update","meta:publish",
        "players:read","players:create","players:update","players:delete",
        "news:read","news:create","news:update","news:delete","news:publish",
        "media:read","media:create","media:delete",
        "submissions:read","submissions:review",
        "audit:read","sync:read","sync:run","import:run","export:run","settings:read"
    ]},
    "editor": {"description": "Create and edit content", "permissions": [
        "dashboard:view","weapons:read","weapons:create","weapons:update",
        "attachments:read","attachments:create","attachments:update",
        "stats:read","loadouts:read","loadouts:create","loadouts:update",
        "players:read","players:create","players:update",
        "news:read","news:create","news:update",
        "media:read","media:create","submissions:read"
    ]},
    "data_analyst": {"description": "Analyze statistics and propose meta", "permissions": [
        "dashboard:view","weapons:read","attachments:read","stats:read","stats:create","stats:update",
        "meta:read","meta:create","meta:update","loadouts:read","players:read","audit:read","export:run"
    ]},
    "moderator": {"description": "Review submissions and moderate content", "permissions": [
        "dashboard:view","weapons:read","attachments:read","loadouts:read","players:read","news:read",
        "submissions:read","submissions:review","media:read","audit:read"
    ]},
}


def seed_defaults(db: Session):
    # permissions
    existing = {p.code for p in db.query(Permission).all()}
    for code in DEFAULT_PERMISSIONS:
        if code not in existing:
            db.add(Permission(code=code, description=code))
    db.flush()

    perms_by_code = {p.code: p for p in db.query(Permission).all()}
    # roles
    for name, meta in ROLE_DEFS.items():
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(name=name, description=meta["description"], is_system=True)
            db.add(role)
            db.flush()
        # assign permissions (super_admin gets all)
        if name == "super_admin":
            role.permissions = list(perms_by_code.values())
        else:
            role.permissions = [perms_by_code[c] for c in meta["permissions"] if c in perms_by_code]
        db.add(role)
    db.flush()

    # super admin user (env is source of truth for bootstrap admin)
    admin_email = settings.SUPER_ADMIN_EMAIL.lower().strip()
    super_role = db.query(Role).filter(Role.name == "super_admin").first()
    admin = db.query(User).filter(User.email == admin_email).first()
    if not admin:
        # Bootstrap convenience: if an old seeded super admin exists under a different email,
        # update it to the configured credentials so docker/dev logins keep working.
        existing_super_admin = None
        if super_role:
            existing_super_admin = (
                db.query(User)
                .join(User.roles)
                .filter(Role.id == super_role.id)
                .order_by(User.created_at.asc())
                .first()
            )
        if existing_super_admin:
            existing_super_admin.email = admin_email
            existing_super_admin.name = settings.SUPER_ADMIN_NAME
            existing_super_admin.password_hash = hash_password(settings.SUPER_ADMIN_PASSWORD)
            existing_super_admin.is_active = True
            existing_super_admin.is_verified = True
            existing_super_admin.is_archived = False
            existing_super_admin.failed_login_count = 0
            existing_super_admin.locked_until = None
            db.add(existing_super_admin)
        else:
            admin = User(
                email=admin_email,
                name=settings.SUPER_ADMIN_NAME,
                password_hash=hash_password(settings.SUPER_ADMIN_PASSWORD),
                is_active=True,
                is_verified=True,
            )
            if super_role:
                admin.roles = [super_role]
            db.add(admin)
    else:
        # Keep bootstrap admin usable in dev/docker when env credentials change.
        admin.name = settings.SUPER_ADMIN_NAME
        admin.is_active = True
        admin.is_verified = True
        admin.is_archived = False
        admin.failed_login_count = 0
        admin.locked_until = None
        admin.password_hash = hash_password(settings.SUPER_ADMIN_PASSWORD)
        if super_role and super_role not in admin.roles:
            admin.roles = list(admin.roles) + [super_role]
        db.add(admin)

    # default taxonomy
    if db.query(Game).count() == 0:
        game = Game(name="Call of Duty: Warzone", slug="warzone", is_active=True)
        db.add(game); db.flush()
        db.add(Season(game_id=game.id, name="Season 1", slug="season-1", is_active=True))
    # Weapon categories (ensure defaults exist; safe to extend on existing DBs)
    default_cats = ["Assault Rifles", "Battle Rifles", "SMGs", "Shotguns", "LMGs", "Marksman Rifles", "Sniper Rifles", "Pistols", "Launchers", "Melee", "Specials"]
    existing_cats = {c.name.lower(): c for c in db.query(WeaponCategory).all()}
    for i, name in enumerate(default_cats):
        if name.lower() not in existing_cats:
            db.add(WeaponCategory(name=name, slug=name.lower().replace(" ", "-"), sort_order=i))
    if db.query(AttachmentSlot).count() == 0:
        slots = ["Muzzle","Barrel","Optic","Underbarrel","Magazine","Rear Grip","Stock","Ammunition","Laser"]
        for i, name in enumerate(slots):
            db.add(AttachmentSlot(name=name, slug=name.lower().replace(" ", "-"), sort_order=i))

    # default system settings
    defaults = {
        "site.name": {"value": "ADEL WARZONE INTELLIGENCE"},
        "site.tagline": {"value": "Premium Warzone intelligence, meta, and loadout control."},
        "site.primary_color": {"value": "#D90429"},
        "site.maintenance_mode": {"value": False},
        "submissions.enabled": {"value": True},
    }
    for key, val in defaults.items():
        if not db.query(SystemSetting).filter(SystemSetting.key == key).first():
            db.add(SystemSetting(key=key, value=val, description=key))

    db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # For dev/bootstrap convenience: create tables if they don't exist.
    # Production should use Alembic migrations.
    Base.metadata.create_all(bind=engine)
    os.makedirs(settings.LOCAL_STORAGE_PATH, exist_ok=True)
    db = SessionLocal()
    try:
        seed_defaults(db)
    finally:
        db.close()
    yield


app = FastAPI(title=settings.APP_NAME, version="1.0.0", lifespan=lifespan)


@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError):
    # Avoid leaking DB internals; return a safe conflict message.
    return JSONResponse(status_code=409, content={"detail": "Database constraint conflict. The record may already exist or is referenced by other data."})


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    # Basic CSP; adjust for production CDN/media domains as needed.
    response.headers.setdefault("Content-Security-Policy", "default-src 'self' http: https: data: blob:; frame-ancestors 'none'")
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
)

# Static uploads (local dev)
os.makedirs(settings.LOCAL_STORAGE_PATH, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.LOCAL_STORAGE_PATH), name="uploads")


@app.get(f"{settings.API_V1_PREFIX}/health")
def health():
    return {"status": "ok", "service": settings.APP_NAME}


app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(public_router, prefix=settings.API_V1_PREFIX)
app.include_router(admin_router, prefix=settings.API_V1_PREFIX)
