import csv
import io
import json
import os
import re
import uuid
from datetime import datetime, timezone
from typing import Optional, List, Any

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Form, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import desc, func, or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_permissions, require_csrf
from app.database.session import get_db
from app.models import (
    User, Role, Permission, RolePermission, UserRole,
    Weapon, WeaponCategory, WeaponStatistic, StatisticVersion,
    Attachment, AttachmentSlot, WeaponCompatibility,
    Loadout, LoadoutAttachment, MetaRanking, MetaHistory,
    Player, Team, PlayerSetting, News, NewsCategory, Patch,
    Media, Submission, AuditLog, SystemSetting, Notification,
    DataSource, SyncJob, SyncLog, ImportJob, Game, GameVersion, Season,
)
from app.services.audit import log_audit
from app.utils.common import slugify, paginate, paged_response, get_or_404
from app.core.config import settings
from app.core.security import hash_password, validate_password_strength

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_csrf)])


# ---------- helpers ----------

def ensure_unique_slug(db: Session, model, base: str, exclude_id=None):
    slug = slugify(base)
    candidate = slug
    i = 2
    while True:
        q = db.query(model).filter(model.slug == candidate)
        if exclude_id:
            q = q.filter(model.id != exclude_id)
        if not q.first():
            return candidate
        candidate = f"{slug}-{i}"
        i += 1


def parse_uuid(val: Optional[str]):
    if not val:
        return None
    try:
        return uuid.UUID(str(val))
    except Exception:
        raise HTTPException(status_code=400, detail=f"Invalid UUID: {val}")


# ---------- Dashboard / Analytics ----------

@router.get("/dashboard", dependencies=[Depends(require_permissions("dashboard:view"))])
def dashboard(db: Session = Depends(get_db)):
    def count(model, **filters):
        q = db.query(func.count(model.id))
        for k, v in filters.items():
            q = q.filter(getattr(model, k) == v)
        return q.scalar() or 0

    total_weapons = count(Weapon)
    total_attachments = count(Attachment)
    total_loadouts = count(Loadout)
    total_players = count(Player)
    total_users = count(User)
    published_news = db.query(func.count(News.id)).filter(News.status == "published", News.is_archived == False).scalar() or 0
    pending_submissions = db.query(func.count(Submission.id)).filter(Submission.status == "pending").scalar() or 0
    archived_records = (
        (db.query(func.count(Weapon.id)).filter(Weapon.is_archived == True).scalar() or 0)
        + (db.query(func.count(Attachment.id)).filter(Attachment.is_archived == True).scalar() or 0)
        + (db.query(func.count(News.id)).filter(News.is_archived == True).scalar() or 0)
    )

    # meta distribution
    meta_rows = db.query(MetaRanking.tier, func.count(MetaRanking.id)).filter(MetaRanking.is_current == True, MetaRanking.status == "published").group_by(MetaRanking.tier).all()
    meta_distribution = {t: c for t, c in meta_rows}

    # recent activity
    recent_logs = db.query(AuditLog).order_by(desc(AuditLog.created_at)).limit(10).all()
    recent_weapons = db.query(Weapon).order_by(desc(Weapon.updated_at)).limit(5).all()
    recent_news = db.query(News).order_by(desc(News.updated_at)).limit(5).all()

    # sync status
    last_sync = db.query(SyncJob).order_by(desc(SyncJob.created_at)).first()
    # popular weapons by popularity
    popular = (
        db.query(MetaRanking).options(joinedload(MetaRanking.weapon))
        .filter(MetaRanking.is_current == True, MetaRanking.status == "published")
        .order_by(desc(MetaRanking.popularity)).limit(5).all()
    )

    return {
        "stats": {
            "total_weapons": total_weapons,
            "total_attachments": total_attachments,
            "total_loadouts": total_loadouts,
            "total_players": total_players,
            "total_users": total_users,
            "published_news": published_news,
            "pending_submissions": pending_submissions,
            "archived_records": archived_records,
        },
        "meta_distribution": meta_distribution,
        "recent_activity": [
            {
                "id": str(l.id), "action": l.action, "entity_type": l.entity_type,
                "entity_id": l.entity_id, "created_at": l.created_at.isoformat(), "result": l.result,
            } for l in recent_logs
        ],
        "recent_weapons": [{"id": str(w.id), "name": w.name, "slug": w.slug, "updated_at": w.updated_at.isoformat(), "status": w.status} for w in recent_weapons],
        "recent_news": [{"id": str(n.id), "title": n.title, "slug": n.slug, "updated_at": n.updated_at.isoformat(), "status": n.status} for n in recent_news],
        "popular_weapons": [{"id": str(m.weapon.id), "name": m.weapon.name, "popularity": m.popularity, "tier": m.tier} for m in popular if m.weapon],
        "sync_status": {
            "last_job_status": last_sync.status if last_sync else None,
            "last_job_at": last_sync.created_at.isoformat() if last_sync else None,
            "last_error": last_sync.error_message if last_sync and last_sync.status == "failed" else None,
        },
    }


# ---------- Taxonomy / lookups ----------

class CategoryIn(BaseModel):
    name: str
    slug: Optional[str] = None
    sort_order: int = 0

@router.get("/categories", dependencies=[Depends(require_permissions("weapons:read"))])
def admin_list_categories(db: Session = Depends(get_db)):
    items = db.query(WeaponCategory).order_by(WeaponCategory.sort_order.asc(), WeaponCategory.name.asc()).all()
    return [{"id": str(c.id), "name": c.name, "slug": c.slug, "sort_order": c.sort_order} for c in items]

@router.post("/categories", dependencies=[Depends(require_permissions("weapons:create"))])
def admin_create_category(payload: CategoryIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    slug = ensure_unique_slug(db, WeaponCategory, payload.slug or payload.name)
    c = WeaponCategory(name=payload.name.strip(), slug=slug, sort_order=payload.sort_order)
    db.add(c)
    log_audit(db, user_id=user.id, action="create", entity_type="weapon_category", entity_id=None, new_values={"name": c.name, "slug": c.slug}, request=request)
    db.commit()
    db.refresh(c)
    return {"id": str(c.id), "name": c.name, "slug": c.slug, "sort_order": c.sort_order}

@router.put("/categories/{id}", dependencies=[Depends(require_permissions("weapons:update"))])
def admin_update_category(id: str, payload: CategoryIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = get_or_404(db, WeaponCategory, parse_uuid(id))
    before = {"name": c.name, "slug": c.slug, "sort_order": c.sort_order}
    c.name = payload.name.strip()
    c.slug = ensure_unique_slug(db, WeaponCategory, payload.slug or payload.name, exclude_id=c.id)
    c.sort_order = payload.sort_order
    log_audit(db, user_id=user.id, action="update", entity_type="weapon_category", entity_id=str(c.id), previous_values=before, new_values={"name": c.name, "slug": c.slug}, request=request)
    db.commit()
    return {"ok": True}

@router.delete("/categories/{id}", dependencies=[Depends(require_permissions("weapons:delete"))])
def admin_delete_category(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = get_or_404(db, WeaponCategory, parse_uuid(id))
    in_use = db.query(func.count(Weapon.id)).filter(Weapon.category_id == c.id).scalar() or 0
    if in_use > 0:
        raise HTTPException(status_code=400, detail="Category is in use by weapons and cannot be deleted.")
    log_audit(db, user_id=user.id, action="delete", entity_type="weapon_category", entity_id=str(c.id), previous_values={"name": c.name}, request=request)
    db.delete(c)
    db.commit()
    return {"ok": True}


# ---------- Games / Seasons ----------

class GameIn(BaseModel):
    name: str
    slug: Optional[str] = None
    is_active: bool = True

@router.get("/games", dependencies=[Depends(require_permissions("weapons:read"))])
def admin_list_games(db: Session = Depends(get_db)):
    items = db.query(Game).order_by(Game.name.asc()).all()
    return [{"id": str(g.id), "name": g.name, "slug": g.slug, "is_active": g.is_active} for g in items]

@router.post("/games", dependencies=[Depends(require_permissions("weapons:create"))])
def admin_create_game(payload: GameIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    g = Game(name=payload.name.strip(), slug=ensure_unique_slug(db, Game, payload.slug or payload.name), is_active=payload.is_active)
    db.add(g)
    log_audit(db, user_id=user.id, action="create", entity_type="game", entity_id=None, new_values={"name": g.name}, request=request)
    db.commit(); db.refresh(g)
    return {"id": str(g.id), "name": g.name, "slug": g.slug}

class SeasonIn(BaseModel):
    game_id: str
    name: str
    slug: Optional[str] = None
    is_active: bool = False

@router.get("/seasons", dependencies=[Depends(require_permissions("weapons:read"))])
def admin_list_seasons(db: Session = Depends(get_db), game_id: Optional[str] = None):
    q = db.query(Season)
    if game_id:
        q = q.filter(Season.game_id == parse_uuid(game_id))
    items = q.order_by(desc(Season.created_at)).all()
    return [{"id": str(s.id), "game_id": str(s.game_id), "name": s.name, "slug": s.slug, "is_active": s.is_active} for s in items]

@router.post("/seasons", dependencies=[Depends(require_permissions("weapons:create"))])
def admin_create_season(payload: SeasonIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    game = get_or_404(db, Game, parse_uuid(payload.game_id))
    base_slug = slugify(payload.slug or payload.name)
    slug = base_slug
    i = 2
    while db.query(Season).filter(Season.game_id == game.id, Season.slug == slug).first():
        slug = f"{base_slug}-{i}"
        i += 1
    s = Season(game_id=game.id, name=payload.name.strip(), slug=slug, is_active=payload.is_active)
    db.add(s)
    log_audit(db, user_id=user.id, action="create", entity_type="season", entity_id=None, new_values={"name": s.name, "slug": s.slug}, request=request)
    db.commit()
    db.refresh(s)
    return {"id": str(s.id), "name": s.name, "slug": s.slug}

# ---------- Weapons ----------

class WeaponIn(BaseModel):
    name: str
    slug: Optional[str] = None
    internal_id: Optional[str] = None
    description: str = ""
    category_id: str
    game_id: str
    game_version_id: Optional[str] = None
    season_id: Optional[str] = None
    image_url: Optional[str] = None
    icon_url: Optional[str] = None
    manufacturer: Optional[str] = None
    unlock_requirements: Optional[str] = None
    rarity: Optional[str] = None
    status: str = "draft"

@router.get("/weapons", dependencies=[Depends(require_permissions("weapons:read"))])
def admin_list_weapons(
    db: Session = Depends(get_db),
    q: Optional[str] = None,
    status: Optional[str] = None,
    category_id: Optional[str] = None,
    page: int = 1,
    page_size: int = 25,
    include_archived: bool = False,
):
    page, page_size, offset = paginate(page, page_size)
    query = db.query(Weapon).options(joinedload(Weapon.category), joinedload(Weapon.game), joinedload(Weapon.season))
    if not include_archived:
        query = query.filter(Weapon.is_archived == False)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Weapon.name.ilike(like), Weapon.slug.ilike(like), Weapon.internal_id.ilike(like)))
    if status:
        query = query.filter(Weapon.status == status)
    if category_id:
        query = query.filter(Weapon.category_id == parse_uuid(category_id))
    query = query.order_by(desc(Weapon.updated_at))
    total = query.count()
    items = query.offset(offset).limit(page_size).all()
    return paged_response([
        {
            "id": str(w.id), "name": w.name, "slug": w.slug, "internal_id": w.internal_id,
            "description": w.description, "status": w.status, "is_archived": w.is_archived,
            "image_url": w.image_url, "icon_url": w.icon_url, "manufacturer": w.manufacturer,
            "unlock_requirements": w.unlock_requirements, "rarity": w.rarity,
            "category": {"id": str(w.category.id), "name": w.category.name} if w.category else None,
            "game": {"id": str(w.game.id), "name": w.game.name} if w.game else None,
            "season": {"id": str(w.season.id), "name": w.season.name} if w.season else None,
            "updated_at": w.updated_at.isoformat(), "published_at": w.published_at.isoformat() if w.published_at else None,
        } for w in items
    ], total, page, page_size)

@router.get("/weapons/{id}", dependencies=[Depends(require_permissions("weapons:read"))])
def admin_get_weapon(id: str, db: Session = Depends(get_db)):
    w = db.query(Weapon).options(joinedload(Weapon.category), joinedload(Weapon.game), joinedload(Weapon.season)).filter(Weapon.id == parse_uuid(id)).first()
    if not w:
        raise HTTPException(status_code=404, detail="Weapon not found")
    return {
        "id": str(w.id), "name": w.name, "slug": w.slug, "internal_id": w.internal_id,
        "description": w.description, "status": w.status, "is_archived": w.is_archived,
        "category_id": str(w.category_id), "game_id": str(w.game_id),
        "game_version_id": str(w.game_version_id) if w.game_version_id else None,
        "season_id": str(w.season_id) if w.season_id else None,
        "image_url": w.image_url, "icon_url": w.icon_url, "manufacturer": w.manufacturer,
        "unlock_requirements": w.unlock_requirements, "rarity": w.rarity,
        "published_at": w.published_at.isoformat() if w.published_at else None,
        "created_at": w.created_at.isoformat(), "updated_at": w.updated_at.isoformat(),
    }

@router.post("/weapons", dependencies=[Depends(require_permissions("weapons:create"))])
def admin_create_weapon(payload: WeaponIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    w = Weapon(
        name=payload.name.strip(),
        slug=ensure_unique_slug(db, Weapon, payload.slug or payload.name),
        internal_id=payload.internal_id,
        description=payload.description or "",
        category_id=parse_uuid(payload.category_id),
        game_id=parse_uuid(payload.game_id),
        game_version_id=parse_uuid(payload.game_version_id) if payload.game_version_id else None,
        season_id=parse_uuid(payload.season_id) if payload.season_id else None,
        image_url=payload.image_url,
        icon_url=payload.icon_url,
        manufacturer=payload.manufacturer,
        unlock_requirements=payload.unlock_requirements,
        rarity=payload.rarity,
        status=payload.status if payload.status in ("draft", "published") else "draft",
        published_at=datetime.now(timezone.utc) if payload.status == "published" else None,
    )
    db.add(w)
    db.flush()
    log_audit(db, user_id=user.id, action="create", entity_type="weapon", entity_id=str(w.id), new_values={"name": w.name, "slug": w.slug}, request=request)
    db.commit(); db.refresh(w)
    return {"id": str(w.id), "slug": w.slug}

@router.put("/weapons/{id}", dependencies=[Depends(require_permissions("weapons:update"))])
def admin_update_weapon(id: str, payload: WeaponIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    w = get_or_404(db, Weapon, parse_uuid(id))
    before = {"name": w.name, "slug": w.slug, "status": w.status, "category_id": str(w.category_id)}
    w.name = payload.name.strip()
    w.slug = ensure_unique_slug(db, Weapon, payload.slug or payload.name, exclude_id=w.id)
    w.internal_id = payload.internal_id
    w.description = payload.description or ""
    w.category_id = parse_uuid(payload.category_id)
    w.game_id = parse_uuid(payload.game_id)
    w.game_version_id = parse_uuid(payload.game_version_id) if payload.game_version_id else None
    w.season_id = parse_uuid(payload.season_id) if payload.season_id else None
    w.image_url = payload.image_url
    w.icon_url = payload.icon_url
    w.manufacturer = payload.manufacturer
    w.unlock_requirements = payload.unlock_requirements
    w.rarity = payload.rarity
    if payload.status in ("draft", "published", "archived"):
        if payload.status == "published" and w.status != "published":
            w.published_at = datetime.now(timezone.utc)
        if payload.status == "archived":
            w.is_archived = True
            w.archived_at = datetime.now(timezone.utc)
        elif w.is_archived and payload.status in ("draft", "published"):
            # explicit un-archive via update is allowed only when status is changed back
            w.is_archived = False
            w.archived_at = None
        w.status = payload.status
    log_audit(db, user_id=user.id, action="update", entity_type="weapon", entity_id=str(w.id), previous_values=before, new_values={"name": w.name, "slug": w.slug, "status": w.status}, request=request)
    db.commit()
    return {"ok": True}

@router.post("/weapons/{id}/publish", dependencies=[Depends(require_permissions("weapons:publish"))])
def admin_publish_weapon(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    w = get_or_404(db, Weapon, parse_uuid(id))
    before = {"status": w.status}
    w.status = "published"
    w.is_archived = False
    w.archived_at = None
    w.published_at = datetime.now(timezone.utc)
    log_audit(db, user_id=user.id, action="publish", entity_type="weapon", entity_id=str(w.id), previous_values=before, new_values={"status": w.status}, request=request)
    db.commit()
    return {"ok": True}

@router.post("/weapons/{id}/unpublish", dependencies=[Depends(require_permissions("weapons:publish"))])
def admin_unpublish_weapon(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    w = get_or_404(db, Weapon, parse_uuid(id))
    before = {"status": w.status}
    w.status = "draft"
    log_audit(db, user_id=user.id, action="unpublish", entity_type="weapon", entity_id=str(w.id), previous_values=before, new_values={"status": w.status}, request=request)
    db.commit()
    return {"ok": True}

@router.post("/weapons/{id}/archive", dependencies=[Depends(require_permissions("weapons:delete"))])
def admin_archive_weapon(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    w = get_or_404(db, Weapon, parse_uuid(id))
    w.is_archived = True
    w.archived_at = datetime.now(timezone.utc)
    w.status = "archived"
    log_audit(db, user_id=user.id, action="archive", entity_type="weapon", entity_id=str(w.id), request=request)
    db.commit()
    return {"ok": True}

@router.post("/weapons/{id}/restore", dependencies=[Depends(require_permissions("weapons:delete"))])
def admin_restore_weapon(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    w = get_or_404(db, Weapon, parse_uuid(id))
    w.is_archived = False
    w.archived_at = None
    w.status = "draft"
    log_audit(db, user_id=user.id, action="restore", entity_type="weapon", entity_id=str(w.id), request=request)
    db.commit()
    return {"ok": True}

@router.post("/weapons/{id}/duplicate", dependencies=[Depends(require_permissions("weapons:create"))])
def admin_duplicate_weapon(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    w = get_or_404(db, Weapon, parse_uuid(id))
    copy = Weapon(
        name=f"{w.name} (Copy)",
        slug=ensure_unique_slug(db, Weapon, f"{w.slug}-copy"),
        internal_id=None,
        description=w.description,
        category_id=w.category_id,
        game_id=w.game_id,
        game_version_id=w.game_version_id,
        season_id=w.season_id,
        image_url=w.image_url,
        icon_url=w.icon_url,
        manufacturer=w.manufacturer,
        unlock_requirements=w.unlock_requirements,
        rarity=w.rarity,
        status="draft",
    )
    db.add(copy)
    db.flush()
    log_audit(db, user_id=user.id, action="duplicate", entity_type="weapon", entity_id=str(copy.id), previous_values={"source_id": str(w.id)}, request=request)
    db.commit(); db.refresh(copy)
    return {"id": str(copy.id), "slug": copy.slug}

@router.delete("/weapons/{id}", dependencies=[Depends(require_permissions("weapons:delete"))])
def admin_delete_weapon(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    w = get_or_404(db, Weapon, parse_uuid(id))
    # safe delete: archive instead if has references; hard delete only when clean
    has_stats = db.query(func.count(WeaponStatistic.id)).filter(WeaponStatistic.weapon_id == w.id).scalar() or 0
    has_loadouts = db.query(func.count(Loadout.id)).filter(Loadout.weapon_id == w.id).scalar() or 0
    if has_stats or has_loadouts:
        w.is_archived = True
        w.archived_at = datetime.now(timezone.utc)
        w.status = "archived"
        log_audit(db, user_id=user.id, action="archive", entity_type="weapon", entity_id=str(w.id), metadata={"reason": "delete_requested_but_has_references"}, request=request)
        db.commit()
        return {"ok": True, "archived": True}
    log_audit(db, user_id=user.id, action="delete", entity_type="weapon", entity_id=str(w.id), previous_values={"name": w.name}, request=request)
    db.delete(w)
    db.commit()
    return {"ok": True, "archived": False}

class BulkWeaponAction(BaseModel):
    ids: List[str]
    action: str  # publish|unpublish|archive|restore

@router.post("/weapons/bulk", dependencies=[Depends(require_permissions("weapons:update"))])
def admin_bulk_weapons(payload: BulkWeaponAction, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ids = [parse_uuid(i) for i in payload.ids]
    items = db.query(Weapon).filter(Weapon.id.in_(ids)).all()
    for w in items:
        if payload.action == "publish":
            w.status = "published"; w.is_archived = False; w.published_at = datetime.now(timezone.utc)
        elif payload.action == "unpublish":
            w.status = "draft"
        elif payload.action == "archive":
            w.is_archived = True; w.archived_at = datetime.now(timezone.utc); w.status = "archived"
        elif payload.action == "restore":
            w.is_archived = False; w.archived_at = None; w.status = "draft"
        else:
            raise HTTPException(status_code=400, detail="Unsupported bulk action")
        db.add(w)
    log_audit(db, user_id=user.id, action="bulk_update", entity_type="weapon", entity_id=",".join(payload.ids[:10]), new_values={"action": payload.action, "count": len(items)}, request=request)
    db.commit()
    return {"ok": True, "count": len(items)}

# ---------- Attachment Slots ----------

class SlotIn(BaseModel):
    name: str
    slug: Optional[str] = None
    sort_order: int = 0

@router.get("/attachment-slots", dependencies=[Depends(require_permissions("attachments:read"))])
def admin_list_slots(db: Session = Depends(get_db)):
    items = db.query(AttachmentSlot).order_by(AttachmentSlot.sort_order.asc()).all()
    return [{"id": str(s.id), "name": s.name, "slug": s.slug, "sort_order": s.sort_order} for s in items]

@router.post("/attachment-slots", dependencies=[Depends(require_permissions("attachments:create"))])
def admin_create_slot(payload: SlotIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = AttachmentSlot(name=payload.name.strip(), slug=ensure_unique_slug(db, AttachmentSlot, payload.slug or payload.name), sort_order=payload.sort_order)
    db.add(s); log_audit(db, user_id=user.id, action="create", entity_type="attachment_slot", new_values={"name": s.name}, request=request); db.commit(); db.refresh(s)
    return {"id": str(s.id), "name": s.name, "slug": s.slug}

# ---------- Attachments ----------

class AttachmentIn(BaseModel):
    name: str
    slug: Optional[str] = None
    slot_id: str
    image_url: Optional[str] = None
    description: str = ""
    unlock_requirements: Optional[str] = None
    advantages: List[str] = []
    disadvantages: List[str] = []
    stat_effects: dict = {}
    status: str = "draft"
    compatible_weapon_ids: List[str] = []

@router.get("/attachments", dependencies=[Depends(require_permissions("attachments:read"))])
def admin_list_attachments(db: Session = Depends(get_db), q: Optional[str] = None, slot_id: Optional[str] = None, page: int = 1, page_size: int = 25, include_archived: bool = False):
    page, page_size, offset = paginate(page, page_size)
    query = db.query(Attachment).options(joinedload(Attachment.slot))
    if not include_archived:
        query = query.filter(Attachment.is_archived == False)
    if q:
        like = f"%{q.strip()}%"; query = query.filter(Attachment.name.ilike(like))
    if slot_id:
        query = query.filter(Attachment.slot_id == parse_uuid(slot_id))
    query = query.order_by(desc(Attachment.updated_at))
    total = query.count(); items = query.offset(offset).limit(page_size).all()
    return paged_response([
        {"id": str(a.id), "name": a.name, "slug": a.slug, "slot": {"id": str(a.slot.id), "name": a.slot.name} if a.slot else None,
         "status": a.status, "is_archived": a.is_archived, "image_url": a.image_url, "updated_at": a.updated_at.isoformat()}
        for a in items
    ], total, page, page_size)

@router.get("/attachments/{id}", dependencies=[Depends(require_permissions("attachments:read"))])
def admin_get_attachment(id: str, db: Session = Depends(get_db)):
    a = db.query(Attachment).options(joinedload(Attachment.slot)).filter(Attachment.id == parse_uuid(id)).first()
    if not a: raise HTTPException(status_code=404, detail="Attachment not found")
    compat = db.query(WeaponCompatibility).filter(WeaponCompatibility.attachment_id == a.id).all()
    return {
        "id": str(a.id), "name": a.name, "slug": a.slug, "slot_id": str(a.slot_id),
        "image_url": a.image_url, "description": a.description, "unlock_requirements": a.unlock_requirements,
        "advantages": a.advantages or [], "disadvantages": a.disadvantages or [], "stat_effects": a.stat_effects or {},
        "status": a.status, "is_archived": a.is_archived, "compatible_weapon_ids": [str(c.weapon_id) for c in compat],
    }

@router.post("/attachments", dependencies=[Depends(require_permissions("attachments:create"))])
def admin_create_attachment(payload: AttachmentIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = Attachment(
        name=payload.name.strip(), slug=ensure_unique_slug(db, Attachment, payload.slug or payload.name),
        slot_id=parse_uuid(payload.slot_id), image_url=payload.image_url, description=payload.description or "",
        unlock_requirements=payload.unlock_requirements, advantages=payload.advantages, disadvantages=payload.disadvantages,
        stat_effects=payload.stat_effects, status=payload.status if payload.status in ("draft","published") else "draft",
        published_at=datetime.now(timezone.utc) if payload.status == "published" else None,
    )
    db.add(a); db.flush()
    for wid in set(payload.compatible_weapon_ids):
        db.add(WeaponCompatibility(weapon_id=parse_uuid(wid), attachment_id=a.id))
    log_audit(db, user_id=user.id, action="create", entity_type="attachment", entity_id=str(a.id), new_values={"name": a.name}, request=request)
    db.commit(); db.refresh(a)
    return {"id": str(a.id), "slug": a.slug}

@router.put("/attachments/{id}", dependencies=[Depends(require_permissions("attachments:update"))])
def admin_update_attachment(id: str, payload: AttachmentIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = get_or_404(db, Attachment, parse_uuid(id))
    before = {"name": a.name, "status": a.status}
    a.name = payload.name.strip()
    a.slug = ensure_unique_slug(db, Attachment, payload.slug or payload.name, exclude_id=a.id)
    a.slot_id = parse_uuid(payload.slot_id)
    a.image_url = payload.image_url; a.description = payload.description or ""; a.unlock_requirements = payload.unlock_requirements
    a.advantages = payload.advantages; a.disadvantages = payload.disadvantages; a.stat_effects = payload.stat_effects
    if payload.status in ("draft", "published", "archived"):
        if payload.status == "published" and a.status != "published":
            a.published_at = datetime.now(timezone.utc)
        if payload.status == "archived":
            a.is_archived = True
            a.archived_at = datetime.now(timezone.utc)
        elif a.is_archived and payload.status in ("draft", "published"):
            a.is_archived = False
            a.archived_at = None
        a.status = payload.status
    # replace compat
    db.query(WeaponCompatibility).filter(WeaponCompatibility.attachment_id == a.id).delete()
    for wid in set(payload.compatible_weapon_ids):
        db.add(WeaponCompatibility(weapon_id=parse_uuid(wid), attachment_id=a.id))
    log_audit(db, user_id=user.id, action="update", entity_type="attachment", entity_id=str(a.id), previous_values=before, new_values={"name": a.name}, request=request)
    db.commit()
    return {"ok": True}

@router.post("/attachments/{id}/archive", dependencies=[Depends(require_permissions("attachments:delete"))])
def admin_archive_attachment(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = get_or_404(db, Attachment, parse_uuid(id)); a.is_archived=True; a.archived_at=datetime.now(timezone.utc); a.status="archived"
    log_audit(db, user_id=user.id, action="archive", entity_type="attachment", entity_id=str(a.id), request=request); db.commit(); return {"ok": True}

@router.post("/attachments/{id}/restore", dependencies=[Depends(require_permissions("attachments:delete"))])
def admin_restore_attachment(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = get_or_404(db, Attachment, parse_uuid(id)); a.is_archived=False; a.archived_at=None; a.status="draft"
    log_audit(db, user_id=user.id, action="restore", entity_type="attachment", entity_id=str(a.id), request=request); db.commit(); return {"ok": True}

@router.delete("/attachments/{id}", dependencies=[Depends(require_permissions("attachments:delete"))])
def admin_delete_attachment(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = get_or_404(db, Attachment, parse_uuid(id))
    refs = db.query(func.count(LoadoutAttachment.id)).filter(LoadoutAttachment.attachment_id == a.id).scalar() or 0
    if refs > 0:
        a.is_archived=True; a.archived_at=datetime.now(timezone.utc); a.status="archived"
        log_audit(db, user_id=user.id, action="archive", entity_type="attachment", entity_id=str(a.id), metadata={"reason":"has_refs"}, request=request)
        db.commit(); return {"ok": True, "archived": True}
    db.query(WeaponCompatibility).filter(WeaponCompatibility.attachment_id == a.id).delete()
    log_audit(db, user_id=user.id, action="delete", entity_type="attachment", entity_id=str(a.id), previous_values={"name": a.name}, request=request)
    db.delete(a); db.commit(); return {"ok": True, "archived": False}

# ---------- Weapon Stats (versioned) ----------

class StatIn(BaseModel):
    weapon_id: str
    game_version_id: Optional[str] = None
    patch_id: Optional[str] = None
    damage: Optional[float] = None
    headshot_multiplier: Optional[float] = None
    headshot_damage: Optional[float] = None
    body_damage: Optional[float] = None
    limb_damage: Optional[float] = None
    fire_rate_rpm: Optional[float] = None
    bullet_velocity_mps: Optional[float] = None
    damage_ranges: dict = {}
    recoil_pattern: Optional[str] = None
    recoil_control: Optional[float] = None
    reload_time_s: Optional[float] = None
    ads_time_ms: Optional[float] = None
    sprint_to_fire_ms: Optional[float] = None
    mobility: Optional[float] = None
    magazine_size: Optional[int] = None
    ammo_capacity: Optional[int] = None
    ttk_notes: str = ""
    source: str = "manual"
    verified: bool = False
    is_current: bool = True
    effective_date: Optional[datetime] = None

@router.get("/stats", dependencies=[Depends(require_permissions("stats:read"))])
def admin_list_stats(db: Session = Depends(get_db), weapon_id: Optional[str] = None):
    q = db.query(WeaponStatistic).options(joinedload(WeaponStatistic.weapon))
    if weapon_id:
        q = q.filter(WeaponStatistic.weapon_id == parse_uuid(weapon_id))
    items = q.order_by(desc(WeaponStatistic.is_current), desc(WeaponStatistic.effective_date)).limit(200).all()
    return [
        {"id": str(s.id), "weapon_id": str(s.weapon_id), "weapon_name": s.weapon.name if s.weapon else None,
         "is_current": s.is_current, "effective_date": s.effective_date.isoformat() if s.effective_date else None,
         "source": s.source, "verified": s.verified, "damage": s.damage, "fire_rate_rpm": s.fire_rate_rpm,
         "ads_time_ms": s.ads_time_ms, "bullet_velocity_mps": s.bullet_velocity_mps, "magazine_size": s.magazine_size}
        for s in items
    ]

@router.post("/stats", dependencies=[Depends(require_permissions("stats:create"))])
def admin_create_stat(payload: StatIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    wid = parse_uuid(payload.weapon_id)
    weapon = get_or_404(db, Weapon, wid)
    if payload.is_current:
        # mark previous current as not current (preserve history)
        db.query(WeaponStatistic).filter(WeaponStatistic.weapon_id == wid, WeaponStatistic.is_current == True).update({"is_current": False})
    s = WeaponStatistic(
        weapon_id=wid,
        game_version_id=parse_uuid(payload.game_version_id) if payload.game_version_id else None,
        patch_id=parse_uuid(payload.patch_id) if payload.patch_id else None,
        damage=payload.damage, headshot_multiplier=payload.headshot_multiplier, headshot_damage=payload.headshot_damage,
        body_damage=payload.body_damage, limb_damage=payload.limb_damage, fire_rate_rpm=payload.fire_rate_rpm,
        bullet_velocity_mps=payload.bullet_velocity_mps, damage_ranges=payload.damage_ranges or {},
        recoil_pattern=payload.recoil_pattern, recoil_control=payload.recoil_control, reload_time_s=payload.reload_time_s,
        ads_time_ms=payload.ads_time_ms, sprint_to_fire_ms=payload.sprint_to_fire_ms, mobility=payload.mobility,
        magazine_size=payload.magazine_size, ammo_capacity=payload.ammo_capacity, ttk_notes=payload.ttk_notes,
        source=payload.source, verified=payload.verified, is_current=payload.is_current,
        effective_date=payload.effective_date or datetime.now(timezone.utc), created_by=user.id,
    )
    db.add(s)
    log_audit(db, user_id=user.id, action="create", entity_type="weapon_statistic", entity_id=None, new_values={"weapon_id": str(wid), "is_current": s.is_current}, request=request)
    db.commit(); db.refresh(s)
    return {"id": str(s.id)}

@router.put("/stats/{id}", dependencies=[Depends(require_permissions("stats:update"))])
def admin_update_stat(id: str, payload: StatIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = get_or_404(db, WeaponStatistic, parse_uuid(id))
    before = {"is_current": s.is_current, "damage": s.damage, "fire_rate_rpm": s.fire_rate_rpm}
    if payload.is_current and not s.is_current:
        db.query(WeaponStatistic).filter(WeaponStatistic.weapon_id == s.weapon_id, WeaponStatistic.is_current == True, WeaponStatistic.id != s.id).update({"is_current": False})
    for field in ["damage","headshot_multiplier","headshot_damage","body_damage","limb_damage","fire_rate_rpm","bullet_velocity_mps","damage_ranges","recoil_pattern","recoil_control","reload_time_s","ads_time_ms","sprint_to_fire_ms","mobility","magazine_size","ammo_capacity","ttk_notes","source","verified","is_current"]:
        setattr(s, field, getattr(payload, field))
    s.effective_date = payload.effective_date or s.effective_date
    log_audit(db, user_id=user.id, action="update", entity_type="weapon_statistic", entity_id=str(s.id), previous_values=before, new_values={"is_current": s.is_current, "damage": s.damage}, request=request)
    db.commit()
    return {"ok": True}

@router.delete("/stats/{id}", dependencies=[Depends(require_permissions("stats:delete"))])
def admin_delete_stat(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = get_or_404(db, WeaponStatistic, parse_uuid(id))
    log_audit(db, user_id=user.id, action="delete", entity_type="weapon_statistic", entity_id=str(s.id), previous_values={"weapon_id": str(s.weapon_id)}, request=request)
    db.delete(s); db.commit(); return {"ok": True}

# ---------- Loadouts ----------

class LoadoutIn(BaseModel):
    name: str
    slug: Optional[str] = None
    weapon_id: str
    description: str = ""
    playstyle: str = ""
    is_featured: bool = False
    rank_position: int = 0
    perks: list = []
    equipment: list = []
    status: str = "draft"
    attachments: List[dict] = []  # [{attachment_id, slot_id}]

@router.get("/loadouts", dependencies=[Depends(require_permissions("loadouts:read"))])
def admin_list_loadouts(db: Session = Depends(get_db), q: Optional[str] = None, page: int = 1, page_size: int = 25):
    page, page_size, offset = paginate(page, page_size)
    query = db.query(Loadout).options(joinedload(Loadout.weapon))
    if q:
        like = f"%{q.strip()}%"; query = query.filter(Loadout.name.ilike(like))
    query = query.order_by(desc(Loadout.updated_at))
    total = query.count(); items = query.offset(offset).limit(page_size).all()
    return paged_response([
        {"id": str(l.id), "name": l.name, "slug": l.slug, "weapon": l.weapon.name if l.weapon else None,
         "status": l.status, "is_featured": l.is_featured, "is_archived": l.is_archived, "share_code": l.share_code,
         "updated_at": l.updated_at.isoformat()} for l in items
    ], total, page, page_size)

@router.get("/loadouts/{id}", dependencies=[Depends(require_permissions("loadouts:read"))])
def admin_get_loadout(id: str, db: Session = Depends(get_db)):
    l = db.query(Loadout).options(joinedload(Loadout.weapon)).filter(Loadout.id == parse_uuid(id)).first()
    if not l: raise HTTPException(status_code=404, detail="Loadout not found")
    las = db.query(LoadoutAttachment).filter(LoadoutAttachment.loadout_id == l.id).all()
    return {
        "id": str(l.id), "name": l.name, "slug": l.slug, "weapon_id": str(l.weapon_id),
        "description": l.description, "playstyle": l.playstyle, "is_featured": l.is_featured,
        "rank_position": l.rank_position, "perks": l.perks or [], "equipment": l.equipment or [],
        "status": l.status, "is_archived": l.is_archived, "share_code": l.share_code,
        "attachments": [{"attachment_id": str(x.attachment_id), "slot_id": str(x.slot_id)} for x in las],
    }

def _validate_loadout_attachments(db: Session, weapon_id, attachments: List[dict]):
    # validate compatibility and no duplicate slots
    seen_slots = set()
    for item in attachments:
        slot_id = parse_uuid(item.get("slot_id"))
        att_id = parse_uuid(item.get("attachment_id"))
        if str(slot_id) in seen_slots:
            raise HTTPException(status_code=400, detail="Duplicate attachment slot in loadout")
        seen_slots.add(str(slot_id))
        compat = db.query(WeaponCompatibility).filter(WeaponCompatibility.weapon_id == weapon_id, WeaponCompatibility.attachment_id == att_id).first()
        if not compat:
            # allow if no compatibility rules defined for weapon at all? safer to allow but warn via check; enforce when compat exists system-wide
            has_any = db.query(func.count(WeaponCompatibility.id)).filter(WeaponCompatibility.weapon_id == weapon_id).scalar() or 0
            if has_any > 0:
                raise HTTPException(status_code=400, detail="Attachment is not compatible with selected weapon")
        att = db.get(Attachment, att_id)
        if not att:
            raise HTTPException(status_code=400, detail="Attachment not found")
        if str(att.slot_id) != str(slot_id):
            raise HTTPException(status_code=400, detail="Attachment does not belong to the selected slot")

@router.post("/loadouts", dependencies=[Depends(require_permissions("loadouts:create"))])
def admin_create_loadout(payload: LoadoutIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    weapon_id = parse_uuid(payload.weapon_id)
    get_or_404(db, Weapon, weapon_id)
    _validate_loadout_attachments(db, weapon_id, payload.attachments)
    l = Loadout(
        name=payload.name.strip(), slug=ensure_unique_slug(db, Loadout, payload.slug or payload.name),
        weapon_id=weapon_id, description=payload.description or "", playstyle=payload.playstyle or "",
        is_featured=payload.is_featured, rank_position=payload.rank_position, perks=payload.perks or [],
        equipment=payload.equipment or [], status=payload.status if payload.status in ("draft","published") else "draft",
        published_at=datetime.now(timezone.utc) if payload.status == "published" else None,
        created_by=user.id, share_code=uuid.uuid4().hex[:10],
    )
    db.add(l); db.flush()
    for item in payload.attachments:
        db.add(LoadoutAttachment(loadout_id=l.id, attachment_id=parse_uuid(item["attachment_id"]), slot_id=parse_uuid(item["slot_id"])))
    log_audit(db, user_id=user.id, action="create", entity_type="loadout", entity_id=str(l.id), new_values={"name": l.name}, request=request)
    db.commit(); db.refresh(l)
    return {"id": str(l.id), "slug": l.slug, "share_code": l.share_code}

@router.put("/loadouts/{id}", dependencies=[Depends(require_permissions("loadouts:update"))])
def admin_update_loadout(id: str, payload: LoadoutIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    l = get_or_404(db, Loadout, parse_uuid(id))
    weapon_id = parse_uuid(payload.weapon_id)
    _validate_loadout_attachments(db, weapon_id, payload.attachments)
    before = {"name": l.name, "status": l.status}
    l.name = payload.name.strip(); l.slug = ensure_unique_slug(db, Loadout, payload.slug or payload.name, exclude_id=l.id)
    l.weapon_id = weapon_id; l.description = payload.description or ""; l.playstyle = payload.playstyle or ""
    l.is_featured = payload.is_featured; l.rank_position = payload.rank_position; l.perks = payload.perks or []; l.equipment = payload.equipment or []
    if payload.status in ("draft", "published", "archived"):
        if payload.status == "published" and l.status != "published":
            l.published_at = datetime.now(timezone.utc)
        if payload.status == "archived":
            l.is_archived = True
            l.archived_at = datetime.now(timezone.utc)
        elif l.is_archived and payload.status in ("draft", "published"):
            l.is_archived = False
            l.archived_at = None
        l.status = payload.status
    db.query(LoadoutAttachment).filter(LoadoutAttachment.loadout_id == l.id).delete()
    for item in payload.attachments:
        db.add(LoadoutAttachment(loadout_id=l.id, attachment_id=parse_uuid(item["attachment_id"]), slot_id=parse_uuid(item["slot_id"])))
    log_audit(db, user_id=user.id, action="update", entity_type="loadout", entity_id=str(l.id), previous_values=before, new_values={"name": l.name}, request=request)
    db.commit(); return {"ok": True}

@router.delete("/loadouts/{id}", dependencies=[Depends(require_permissions("loadouts:delete"))])
def admin_delete_loadout(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    l = get_or_404(db, Loadout, parse_uuid(id))
    log_audit(db, user_id=user.id, action="delete", entity_type="loadout", entity_id=str(l.id), previous_values={"name": l.name}, request=request)
    db.delete(l); db.commit(); return {"ok": True}

# ---------- Meta Rankings ----------

class MetaIn(BaseModel):
    weapon_id: str
    tier: str
    rank_position: int = 0
    meta_score: float = 0.0
    popularity: float = 0.0
    recommended_loadout_id: Optional[str] = None
    source: str = "manual"
    status: str = "draft"
    is_current: bool = True
    notes: str = ""

@router.get("/meta", dependencies=[Depends(require_permissions("meta:read"))])
def admin_list_meta(db: Session = Depends(get_db), current_only: bool = False):
    q = db.query(MetaRanking).options(joinedload(MetaRanking.weapon))
    if current_only:
        q = q.filter(MetaRanking.is_current == True)
    items = q.order_by(MetaRanking.tier.asc(), MetaRanking.rank_position.asc()).all()
    return [
        {"id": str(m.id), "weapon_id": str(m.weapon_id), "weapon_name": m.weapon.name if m.weapon else None,
         "tier": m.tier, "rank_position": m.rank_position, "meta_score": m.meta_score, "popularity": m.popularity,
         "status": m.status, "is_current": m.is_current, "source": m.source, "updated_at": m.updated_at.isoformat()}
        for m in items
    ]

@router.post("/meta", dependencies=[Depends(require_permissions("meta:create"))])
def admin_create_meta(payload: MetaIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if payload.tier not in ("S","A","B","C","D"):
        raise HTTPException(status_code=400, detail="Invalid tier")
    wid = parse_uuid(payload.weapon_id)
    get_or_404(db, Weapon, wid)
    if payload.is_current:
        db.query(MetaRanking).filter(MetaRanking.weapon_id == wid, MetaRanking.is_current == True).update({"is_current": False})
    m = MetaRanking(
        weapon_id=wid, tier=payload.tier, rank_position=payload.rank_position, meta_score=payload.meta_score,
        popularity=payload.popularity, recommended_loadout_id=parse_uuid(payload.recommended_loadout_id) if payload.recommended_loadout_id else None,
        source=payload.source, status=payload.status if payload.status in ("draft","published") else "draft",
        is_current=payload.is_current, notes=payload.notes or "",
        published_at=datetime.now(timezone.utc) if payload.status == "published" else None,
    )
    db.add(m); db.flush()
    # history record
    db.add(MetaHistory(weapon_id=wid, tier=m.tier, rank_position=m.rank_position, meta_score=m.meta_score, popularity=m.popularity, source=m.source, recorded_by=user.id))
    log_audit(db, user_id=user.id, action="create", entity_type="meta_ranking", entity_id=str(m.id), new_values={"weapon_id": str(wid), "tier": m.tier}, request=request)
    db.commit(); db.refresh(m)
    return {"id": str(m.id)}

@router.put("/meta/{id}", dependencies=[Depends(require_permissions("meta:update"))])
def admin_update_meta(id: str, payload: MetaIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    m = get_or_404(db, MetaRanking, parse_uuid(id))
    before = {"tier": m.tier, "rank_position": m.rank_position, "status": m.status}
    if payload.tier not in ("S","A","B","C","D"):
        raise HTTPException(status_code=400, detail="Invalid tier")
    if payload.is_current and not m.is_current:
        db.query(MetaRanking).filter(MetaRanking.weapon_id == m.weapon_id, MetaRanking.is_current == True, MetaRanking.id != m.id).update({"is_current": False})
    m.tier = payload.tier; m.rank_position = payload.rank_position; m.meta_score = payload.meta_score; m.popularity = payload.popularity
    m.recommended_loadout_id = parse_uuid(payload.recommended_loadout_id) if payload.recommended_loadout_id else None
    m.source = payload.source; m.is_current = payload.is_current; m.notes = payload.notes or ""
    if payload.status in ("draft","published","archived"):
        if payload.status == "published" and m.status != "published": m.published_at = datetime.now(timezone.utc)
        m.status = payload.status
    db.add(MetaHistory(weapon_id=m.weapon_id, tier=m.tier, rank_position=m.rank_position, meta_score=m.meta_score, popularity=m.popularity, source=m.source, recorded_by=user.id))
    log_audit(db, user_id=user.id, action="update", entity_type="meta_ranking", entity_id=str(m.id), previous_values=before, new_values={"tier": m.tier, "status": m.status}, request=request)
    db.commit(); return {"ok": True}

@router.post("/meta/{id}/publish", dependencies=[Depends(require_permissions("meta:publish"))])
def admin_publish_meta(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    m = get_or_404(db, MetaRanking, parse_uuid(id))
    m.status = "published"; m.published_at = datetime.now(timezone.utc)
    log_audit(db, user_id=user.id, action="publish", entity_type="meta_ranking", entity_id=str(m.id), request=request)
    db.commit(); return {"ok": True}

@router.get("/meta/history/{weapon_id}", dependencies=[Depends(require_permissions("meta:read"))])
def admin_meta_history(weapon_id: str, db: Session = Depends(get_db)):
    items = db.query(MetaHistory).filter(MetaHistory.weapon_id == parse_uuid(weapon_id)).order_by(desc(MetaHistory.recorded_at)).limit(100).all()
    return [{"id": str(h.id), "tier": h.tier, "rank_position": h.rank_position, "meta_score": h.meta_score, "popularity": h.popularity, "source": h.source, "recorded_at": h.recorded_at.isoformat()} for h in items]

# ---------- Teams / Players / Settings ----------

class TeamIn(BaseModel):
    name: str
    slug: Optional[str] = None
    logo_url: Optional[str] = None
    region: Optional[str] = None
    website_url: Optional[str] = None

@router.get("/teams", dependencies=[Depends(require_permissions("players:read"))])
def admin_list_teams(db: Session = Depends(get_db)):
    items = db.query(Team).order_by(Team.name.asc()).all()
    return [{"id": str(t.id), "name": t.name, "slug": t.slug, "logo_url": t.logo_url, "region": t.region} for t in items]

@router.post("/teams", dependencies=[Depends(require_permissions("players:create"))])
def admin_create_team(payload: TeamIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    t = Team(name=payload.name.strip(), slug=ensure_unique_slug(db, Team, payload.slug or payload.name), logo_url=payload.logo_url, region=payload.region, website_url=payload.website_url)
    db.add(t); log_audit(db, user_id=user.id, action="create", entity_type="team", new_values={"name": t.name}, request=request); db.commit(); db.refresh(t)
    return {"id": str(t.id)}

class PlayerIn(BaseModel):
    display_name: str
    slug: Optional[str] = None
    username: Optional[str] = None
    avatar_url: Optional[str] = None
    team_id: Optional[str] = None
    country: Optional[str] = None
    platform: Optional[str] = None
    input_device: Optional[str] = None
    is_verified: bool = False
    source_url: Optional[str] = None
    social_links: dict = {}
    bio: str = ""
    status: str = "draft"

@router.get("/players", dependencies=[Depends(require_permissions("players:read"))])
def admin_list_players(db: Session = Depends(get_db), q: Optional[str] = None, page: int = 1, page_size: int = 25):
    page, page_size, offset = paginate(page, page_size)
    query = db.query(Player).options(joinedload(Player.team))
    if q:
        like = f"%{q.strip()}%"; query = query.filter(or_(Player.display_name.ilike(like), Player.username.ilike(like)))
    query = query.order_by(desc(Player.updated_at))
    total = query.count(); items = query.offset(offset).limit(page_size).all()
    return paged_response([
        {"id": str(p.id), "display_name": p.display_name, "slug": p.slug, "username": p.username, "team": p.team.name if p.team else None,
         "is_verified": p.is_verified, "status": p.status, "is_archived": p.is_archived, "updated_at": p.updated_at.isoformat()}
        for p in items
    ], total, page, page_size)

@router.post("/players", dependencies=[Depends(require_permissions("players:create"))])
def admin_create_player(payload: PlayerIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = Player(
        display_name=payload.display_name.strip(), slug=ensure_unique_slug(db, Player, payload.slug or payload.display_name),
        username=payload.username, avatar_url=payload.avatar_url, team_id=parse_uuid(payload.team_id) if payload.team_id else None,
        country=payload.country, platform=payload.platform, input_device=payload.input_device, is_verified=payload.is_verified,
        source_url=payload.source_url, social_links=payload.social_links or {}, bio=payload.bio or "",
        status=payload.status if payload.status in ("draft","published") else "draft",
        published_at=datetime.now(timezone.utc) if payload.status == "published" else None,
    )
    db.add(p); log_audit(db, user_id=user.id, action="create", entity_type="player", new_values={"name": p.display_name}, request=request)
    db.commit(); db.refresh(p); return {"id": str(p.id), "slug": p.slug}

@router.put("/players/{id}", dependencies=[Depends(require_permissions("players:update"))])
def admin_update_player(id: str, payload: PlayerIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = get_or_404(db, Player, parse_uuid(id))
    before = {"display_name": p.display_name, "status": p.status}
    p.display_name = payload.display_name.strip(); p.slug = ensure_unique_slug(db, Player, payload.slug or payload.display_name, exclude_id=p.id)
    p.username = payload.username; p.avatar_url = payload.avatar_url; p.team_id = parse_uuid(payload.team_id) if payload.team_id else None
    p.country = payload.country; p.platform = payload.platform; p.input_device = payload.input_device; p.is_verified = payload.is_verified
    p.source_url = payload.source_url; p.social_links = payload.social_links or {}; p.bio = payload.bio or ""
    if payload.status in ("draft", "published", "archived"):
        if payload.status == "published" and p.status != "published":
            p.published_at = datetime.now(timezone.utc)
        if payload.status == "archived":
            p.is_archived = True
            p.archived_at = datetime.now(timezone.utc)
        elif p.is_archived and payload.status in ("draft", "published"):
            p.is_archived = False
            p.archived_at = None
        p.status = payload.status
    log_audit(db, user_id=user.id, action="update", entity_type="player", entity_id=str(p.id), previous_values=before, new_values={"display_name": p.display_name}, request=request)
    db.commit(); return {"ok": True}

@router.delete("/players/{id}", dependencies=[Depends(require_permissions("players:delete"))])
def admin_delete_player(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = get_or_404(db, Player, parse_uuid(id))
    log_audit(db, user_id=user.id, action="delete", entity_type="player", entity_id=str(p.id), previous_values={"name": p.display_name}, request=request)
    db.delete(p); db.commit(); return {"ok": True}

class PlayerSettingIn(BaseModel):
    player_id: str
    setting_type: str  # controller/mkb
    horizontal_sensitivity: Optional[float] = None
    vertical_sensitivity: Optional[float] = None
    ads_sensitivity: Optional[float] = None
    aim_response_curve: Optional[str] = None
    deadzone: Optional[str] = None
    button_layout: Optional[str] = None
    mouse_dpi: Optional[int] = None
    mouse_sensitivity: Optional[float] = None
    ads_multiplier: Optional[float] = None
    polling_rate: Optional[int] = None
    keybinds: dict = {}
    fov: Optional[int] = None
    graphics: dict = {}
    audio: dict = {}
    source_url: Optional[str] = None
    verified: bool = False

@router.post("/player-settings", dependencies=[Depends(require_permissions("players:update"))])
def admin_upsert_player_setting(payload: PlayerSettingIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pid = parse_uuid(payload.player_id)
    get_or_404(db, Player, pid)
    s = db.query(PlayerSetting).filter(PlayerSetting.player_id == pid, PlayerSetting.setting_type == payload.setting_type).first()
    if not s:
        s = PlayerSetting(player_id=pid, setting_type=payload.setting_type)
        db.add(s)
    for field in ["horizontal_sensitivity","vertical_sensitivity","ads_sensitivity","aim_response_curve","deadzone","button_layout","mouse_dpi","mouse_sensitivity","ads_multiplier","polling_rate","keybinds","fov","graphics","audio","source_url","verified"]:
        setattr(s, field, getattr(payload, field))
    log_audit(db, user_id=user.id, action="upsert", entity_type="player_setting", entity_id=str(pid), new_values={"setting_type": payload.setting_type}, request=request)
    db.commit(); db.refresh(s); return {"id": str(s.id)}

# ---------- News / Patches ----------

class NewsCategoryIn(BaseModel):
    name: str
    slug: Optional[str] = None

@router.get("/news-categories", dependencies=[Depends(require_permissions("news:read"))])
def admin_list_news_categories(db: Session = Depends(get_db)):
    return [{"id": str(c.id), "name": c.name, "slug": c.slug} for c in db.query(NewsCategory).order_by(NewsCategory.name.asc()).all()]

@router.post("/news-categories", dependencies=[Depends(require_permissions("news:create"))])
def admin_create_news_category(payload: NewsCategoryIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = NewsCategory(name=payload.name.strip(), slug=ensure_unique_slug(db, NewsCategory, payload.slug or payload.name))
    db.add(c); log_audit(db, user_id=user.id, action="create", entity_type="news_category", new_values={"name": c.name}, request=request)
    db.commit(); db.refresh(c); return {"id": str(c.id)}

class NewsIn(BaseModel):
    title: str
    slug: Optional[str] = None
    excerpt: str = ""
    content: str = ""
    cover_image_url: Optional[str] = None
    category_id: Optional[str] = None
    patch_id: Optional[str] = None
    related_weapon_ids: list = []
    status: str = "draft"
    scheduled_at: Optional[datetime] = None

@router.get("/news", dependencies=[Depends(require_permissions("news:read"))])
def admin_list_news(db: Session = Depends(get_db), q: Optional[str] = None, page: int = 1, page_size: int = 25):
    page, page_size, offset = paginate(page, page_size)
    query = db.query(News).options(joinedload(News.category), joinedload(News.author))
    if q:
        like = f"%{q.strip()}%"; query = query.filter(News.title.ilike(like))
    query = query.order_by(desc(News.updated_at))
    total = query.count(); items = query.offset(offset).limit(page_size).all()
    return paged_response([
        {"id": str(n.id), "title": n.title, "slug": n.slug, "status": n.status, "is_archived": n.is_archived,
         "category": n.category.name if n.category else None, "published_at": n.published_at.isoformat() if n.published_at else None,
         "updated_at": n.updated_at.isoformat()} for n in items
    ], total, page, page_size)

@router.post("/news", dependencies=[Depends(require_permissions("news:create"))])
def admin_create_news(payload: NewsIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    n = News(
        title=payload.title.strip(), slug=ensure_unique_slug(db, News, payload.slug or payload.title),
        excerpt=payload.excerpt or "", content=payload.content or "", cover_image_url=payload.cover_image_url,
        category_id=parse_uuid(payload.category_id) if payload.category_id else None,
        patch_id=parse_uuid(payload.patch_id) if payload.patch_id else None,
        related_weapon_ids=payload.related_weapon_ids or [], author_id=user.id,
        status=payload.status if payload.status in ("draft","published") else "draft",
        published_at=datetime.now(timezone.utc) if payload.status == "published" else None,
        scheduled_at=payload.scheduled_at,
    )
    db.add(n); log_audit(db, user_id=user.id, action="create", entity_type="news", new_values={"title": n.title}, request=request)
    db.commit(); db.refresh(n); return {"id": str(n.id), "slug": n.slug}

@router.put("/news/{id}", dependencies=[Depends(require_permissions("news:update"))])
def admin_update_news(id: str, payload: NewsIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    n = get_or_404(db, News, parse_uuid(id))
    before = {"title": n.title, "status": n.status}
    n.title = payload.title.strip(); n.slug = ensure_unique_slug(db, News, payload.slug or payload.title, exclude_id=n.id)
    n.excerpt = payload.excerpt or ""; n.content = payload.content or ""; n.cover_image_url = payload.cover_image_url
    n.category_id = parse_uuid(payload.category_id) if payload.category_id else None
    n.patch_id = parse_uuid(payload.patch_id) if payload.patch_id else None
    n.related_weapon_ids = payload.related_weapon_ids or []; n.scheduled_at = payload.scheduled_at
    if payload.status in ("draft", "published", "archived"):
        if payload.status == "published" and n.status != "published":
            n.published_at = datetime.now(timezone.utc)
        if payload.status == "archived":
            n.is_archived = True
            n.archived_at = datetime.now(timezone.utc)
        elif n.is_archived and payload.status in ("draft", "published"):
            n.is_archived = False
            n.archived_at = None
        n.status = payload.status
    log_audit(db, user_id=user.id, action="update", entity_type="news", entity_id=str(n.id), previous_values=before, new_values={"title": n.title}, request=request)
    db.commit(); return {"ok": True}

@router.delete("/news/{id}", dependencies=[Depends(require_permissions("news:delete"))])
def admin_delete_news(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    n = get_or_404(db, News, parse_uuid(id))
    log_audit(db, user_id=user.id, action="delete", entity_type="news", entity_id=str(n.id), previous_values={"title": n.title}, request=request)
    db.delete(n); db.commit(); return {"ok": True}

class PatchIn(BaseModel):
    title: str
    slug: Optional[str] = None
    version_label: Optional[str] = None
    summary: str = ""
    content: str = ""
    release_date: Optional[datetime] = None
    source_url: Optional[str] = None
    status: str = "draft"

@router.get("/patches", dependencies=[Depends(require_permissions("news:read"))])
def admin_list_patches(db: Session = Depends(get_db)):
    items = db.query(Patch).order_by(desc(Patch.release_date), desc(Patch.created_at)).all()
    return [{"id": str(p.id), "title": p.title, "slug": p.slug, "version_label": p.version_label, "status": p.status, "release_date": p.release_date.isoformat() if p.release_date else None} for p in items]

@router.post("/patches", dependencies=[Depends(require_permissions("news:create"))])
def admin_create_patch(payload: PatchIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = Patch(title=payload.title.strip(), slug=ensure_unique_slug(db, Patch, payload.slug or payload.title), version_label=payload.version_label,
              summary=payload.summary or "", content=payload.content or "", release_date=payload.release_date, source_url=payload.source_url,
              status=payload.status if payload.status in ("draft","published") else "draft",
              published_at=datetime.now(timezone.utc) if payload.status == "published" else None)
    db.add(p); log_audit(db, user_id=user.id, action="create", entity_type="patch", new_values={"title": p.title}, request=request)
    db.commit(); db.refresh(p); return {"id": str(p.id)}

# ---------- Media ----------

def _safe_filename(name: str) -> str:
    name = os.path.basename(name)
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    return name[:180] or "upload"


@router.get("/media", dependencies=[Depends(require_permissions("media:read"))])
def admin_list_media(db: Session = Depends(get_db), category: Optional[str] = None, q: Optional[str] = None, page: int = 1, page_size: int = 30):
    page, page_size, offset = paginate(page, page_size)
    query = db.query(Media)
    if category: query = query.filter(Media.category == category)
    if q: query = query.filter(Media.original_filename.ilike(f"%{q.strip()}%"))
    query = query.order_by(desc(Media.created_at))
    total = query.count(); items = query.offset(offset).limit(page_size).all()
    return paged_response([
        {"id": str(m.id), "filename": m.filename, "original_filename": m.original_filename, "mime_type": m.mime_type,
         "size_bytes": m.size_bytes, "category": m.category, "url": m.url, "thumbnail_url": m.thumbnail_url,
         "width": m.width, "height": m.height, "created_at": m.created_at.isoformat()}
        for m in items
    ], total, page, page_size)

@router.post("/media/upload", dependencies=[Depends(require_permissions("media:create"))])
async def admin_upload_media(request: Request, category: str = Form("general"), file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    allowed = {"image/jpeg", "image/png", "image/webp", "image/gif"}
    if file.content_type not in allowed:
        raise HTTPException(status_code=400, detail="Unsupported file type. Allowed: JPEG, PNG, WEBP, GIF.")
    content = await file.read()
    max_bytes = 10 * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=400, detail="File too large (max 10MB)")

    # Verify actual image content (do not trust content-type alone)
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(content))
        img.verify()
        # reopen for size/thumbnail after verify()
        img = Image.open(io.BytesIO(content))
        width, height = img.size
        img_format = (img.format or "").upper()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image file")

    allowed_formats = {"JPEG", "PNG", "WEBP", "GIF"}
    if img_format not in allowed_formats:
        raise HTTPException(status_code=400, detail="Unsupported image format")

    storage_dir = os.path.abspath(settings.LOCAL_STORAGE_PATH)
    os.makedirs(storage_dir, exist_ok=True)
    safe = _safe_filename(file.filename or "upload")
    key = f"{uuid.uuid4().hex}_{safe}"
    dest = os.path.join(storage_dir, key)
    with open(dest, "wb") as f:
        f.write(content)
    url = f"/uploads/{key}"

    thumb_url = None
    try:
        thumb = Image.open(io.BytesIO(content))
        thumb.thumbnail((480, 480))
        thumb_name = f"thumb_{key.rsplit('.',1)[0]}.webp"
        thumb_path = os.path.join(storage_dir, thumb_name)
        thumb.save(thumb_path, format="WEBP")
        thumb_url = f"/uploads/{thumb_name}"
    except Exception:
        thumb_url = None

    m = Media(filename=key, original_filename=file.filename or safe, mime_type=file.content_type, size_bytes=len(content),
              category=category, url=url, thumbnail_url=thumb_url, storage_key=key, width=width, height=height, uploaded_by=user.id)
    db.add(m)
    log_audit(db, user_id=user.id, action="upload", entity_type="media", entity_id=None, new_values={"filename": key, "category": category}, request=request)
    db.commit()
    db.refresh(m)
    return {"id": str(m.id), "url": m.url, "thumbnail_url": m.thumbnail_url, "filename": m.original_filename}

@router.delete("/media/{id}", dependencies=[Depends(require_permissions("media:delete"))])
def admin_delete_media(id: str, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    m = get_or_404(db, Media, parse_uuid(id))
    storage_dir = os.path.abspath(settings.LOCAL_STORAGE_PATH)
    for u in [m.url, m.thumbnail_url]:
        if u and u.startswith("/uploads/"):
            path = os.path.abspath(os.path.join(storage_dir, os.path.basename(u)))
            if path.startswith(storage_dir) and os.path.exists(path):
                try:
                    os.remove(path)
                except Exception:
                    pass
    log_audit(db, user_id=user.id, action="delete", entity_type="media", entity_id=str(m.id), previous_values={"filename": m.filename}, request=request)
    db.delete(m)
    db.commit()
    return {"ok": True}

# ---------- Submissions ----------

class SubmissionIn(BaseModel):
    type: str
    title: str
    payload: dict = {}
    source_url: Optional[str] = None
    notes: str = ""

@router.post("/submissions", dependencies=[Depends(get_current_user)])  # any logged-in user can submit
def create_submission(payload: SubmissionIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    allowed = {"weapon","weapon_stat","attachment","loadout","player_setting","correction","news_suggestion"}
    if payload.type not in allowed:
        raise HTTPException(status_code=400, detail="Invalid submission type")
    s = Submission(type=payload.type, title=payload.title.strip(), payload=payload.payload or {}, source_url=payload.source_url, notes=payload.notes or "", submitted_by=user.id)
    db.add(s); log_audit(db, user_id=user.id, action="submit", entity_type="submission", new_values={"type": s.type, "title": s.title}, request=request)
    db.commit(); db.refresh(s)
    # notify admins (broadcast)
    n = Notification(type="submission.new", title="New submission", message=f"{payload.title} ({payload.type})", level="info", link="/admin/submissions")
    db.add(n); db.commit()
    return {"id": str(s.id), "status": s.status}

@router.get("/submissions", dependencies=[Depends(require_permissions("submissions:read"))])
def admin_list_submissions(db: Session = Depends(get_db), status_filter: Optional[str] = None, page: int = 1, page_size: int = 25):
    page, page_size, offset = paginate(page, page_size)
    q = db.query(Submission)
    if status_filter: q = q.filter(Submission.status == status_filter)
    q = q.order_by(desc(Submission.created_at))
    total = q.count(); items = q.offset(offset).limit(page_size).all()
    return paged_response([
        {"id": str(s.id), "type": s.type, "status": s.status, "title": s.title, "submitted_by": str(s.submitted_by) if s.submitted_by else None,
         "created_at": s.created_at.isoformat(), "review_notes": s.review_notes}
        for s in items
    ], total, page, page_size)

class SubmissionReview(BaseModel):
    status: str  # approved/rejected
    review_notes: str = ""

@router.post("/submissions/{id}/review", dependencies=[Depends(require_permissions("submissions:review"))])
def admin_review_submission(id: str, payload: SubmissionReview, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = get_or_404(db, Submission, parse_uuid(id))
    if payload.status not in ("approved","rejected"):
        raise HTTPException(status_code=400, detail="Invalid status")
    s.status = payload.status; s.review_notes = payload.review_notes or ""; s.reviewed_by = user.id; s.reviewed_at = datetime.now(timezone.utc)
    log_audit(db, user_id=user.id, action="review_submission", entity_type="submission", entity_id=str(s.id), new_values={"status": s.status}, request=request)
    db.commit(); return {"ok": True}

# ---------- Audit Logs ----------

@router.get("/audit-logs", dependencies=[Depends(require_permissions("audit:read"))])
def admin_audit_logs(db: Session = Depends(get_db), entity_type: Optional[str] = None, page: int = 1, page_size: int = 50):
    page, page_size, offset = paginate(page, page_size, max_page_size=200)
    q = db.query(AuditLog).order_by(desc(AuditLog.created_at))
    if entity_type: q = q.filter(AuditLog.entity_type == entity_type)
    total = q.count(); items = q.offset(offset).limit(page_size).all()
    return paged_response([
        {"id": str(l.id), "user_id": str(l.user_id) if l.user_id else None, "action": l.action, "entity_type": l.entity_type,
         "entity_id": l.entity_id, "result": l.result, "ip_address": l.ip_address, "created_at": l.created_at.isoformat(),
         "previous_values": l.previous_values, "new_values": l.new_values}
        for l in items
    ], total, page, page_size)

# ---------- Users / Roles (basic management) ----------

class UserCreateIn(BaseModel):
    email: str
    name: str
    password: str
    role_names: List[str] = []

@router.get("/users", dependencies=[Depends(require_permissions("users:read"))])
def admin_list_users(db: Session = Depends(get_db)):
    users = db.query(User).options(joinedload(User.roles)).order_by(desc(User.created_at)).all()
    return [{"id": str(u.id), "email": u.email, "name": u.name, "is_active": u.is_active, "roles": [r.name for r in u.roles], "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None} for u in users]

@router.post("/users", dependencies=[Depends(require_permissions("users:create"))])
def admin_create_user(payload: UserCreateIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    err = validate_password_strength(payload.password)
    if err:
        raise HTTPException(status_code=400, detail=err)
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="Email already exists")

    requested_roles = [r.strip() for r in (payload.role_names or []) if r.strip()]
    caller_role_names = {r.name for r in user.roles}
    if "super_admin" in requested_roles and "super_admin" not in caller_role_names:
        raise HTTPException(status_code=403, detail="Only super admin can assign super_admin role")

    u = User(email=email, name=payload.name.strip(), password_hash=hash_password(payload.password), is_active=True, is_verified=True)
    if requested_roles:
        roles = db.query(Role).filter(Role.name.in_(requested_roles)).all()
        found = {r.name for r in roles}
        missing = [r for r in requested_roles if r not in found]
        if missing:
            raise HTTPException(status_code=400, detail=f"Unknown roles: {', '.join(missing)}")
        u.roles = roles
    db.add(u)
    log_audit(db, user_id=user.id, action="create", entity_type="user", entity_id=None, new_values={"email": email, "roles": requested_roles}, request=request)
    db.commit()
    db.refresh(u)
    return {"id": str(u.id)}

@router.get("/roles", dependencies=[Depends(require_permissions("roles:read"))])
def admin_list_roles(db: Session = Depends(get_db)):
    roles = db.query(Role).options(joinedload(Role.permissions)).order_by(Role.name.asc()).all()
    return [{"id": str(r.id), "name": r.name, "description": r.description, "is_system": r.is_system, "permissions": [p.code for p in r.permissions]} for r in roles]

# ---------- System Settings ----------

class SettingIn(BaseModel):
    key: str
    value: dict
    description: str = ""
    is_sensitive: bool = False

@router.get("/settings", dependencies=[Depends(require_permissions("settings:read"))])
def admin_get_settings(db: Session = Depends(get_db)):
    items = db.query(SystemSetting).order_by(SystemSetting.key.asc()).all()
    return [{"key": s.key, "value": ({"__redacted__": True} if s.is_sensitive else s.value), "description": s.description, "is_sensitive": s.is_sensitive, "updated_at": s.updated_at.isoformat()} for s in items]

@router.put("/settings", dependencies=[Depends(require_permissions("settings:update"))])
def admin_upsert_setting(payload: SettingIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = db.query(SystemSetting).filter(SystemSetting.key == payload.key).first()
    before = {"value": s.value} if s and not s.is_sensitive else None
    if not s:
        s = SystemSetting(key=payload.key)
        db.add(s)
    s.value = payload.value; s.description = payload.description or s.description; s.is_sensitive = payload.is_sensitive; s.updated_by = user.id
    log_audit(db, user_id=user.id, action="upsert", entity_type="system_setting", entity_id=payload.key, previous_values=before, new_values={"key": payload.key}, request=request)
    db.commit(); return {"ok": True}

# ---------- Notifications ----------

@router.get("/notifications", dependencies=[Depends(require_permissions("dashboard:view"))])
def admin_notifications(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items = db.query(Notification).filter(or_(Notification.user_id == user.id, Notification.user_id.is_(None))).order_by(desc(Notification.created_at)).limit(50).all()
    return [{"id": str(n.id), "type": n.type, "title": n.title, "message": n.message, "level": n.level, "is_read": n.is_read, "link": n.link, "created_at": n.created_at.isoformat()} for n in items]

@router.post("/notifications/{id}/read", dependencies=[Depends(require_permissions("dashboard:view"))])
def admin_read_notification(id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    n = get_or_404(db, Notification, parse_uuid(id))
    if n.user_id is not None and n.user_id != user.id:
        raise HTTPException(status_code=403, detail="Not allowed")
    n.is_read = True
    db.commit()
    return {"ok": True}

# ---------- Import / Export ----------

@router.get("/export/{entity}", dependencies=[Depends(require_permissions("export:run"))])
def admin_export(entity: str, request: Request, format: str = "json", db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if entity == "weapons":
        rows = db.query(Weapon).options(joinedload(Weapon.category), joinedload(Weapon.game)).order_by(Weapon.name.asc()).all()
        data = [{"name": w.name, "slug": w.slug, "category": w.category.name if w.category else None, "game": w.game.name if w.game else None, "status": w.status, "description": w.description} for w in rows]
    elif entity == "attachments":
        rows = db.query(Attachment).options(joinedload(Attachment.slot)).order_by(Attachment.name.asc()).all()
        data = [{"name": a.name, "slug": a.slug, "slot": a.slot.name if a.slot else None, "status": a.status, "description": a.description} for a in rows]
    else:
        raise HTTPException(status_code=400, detail="Unsupported export entity")

    log_audit(db, user_id=user.id, action="export", entity_type=entity, new_values={"format": format, "count": len(data)}, request=request)
    db.commit()

    if format == "csv":
        buf = io.StringIO()
        fieldnames = list(data[0].keys()) if data else ["name", "slug", "status"]
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        if data:
            writer.writerows(data)
        output = buf.getvalue()
        return StreamingResponse(iter([output]), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={entity}.csv"})
    return data

@router.post("/import/{entity}", dependencies=[Depends(require_permissions("import:run"))])
async def admin_import(entity: str, request: Request, file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if entity not in ("weapons", "attachments"):
        raise HTTPException(status_code=400, detail="Unsupported import entity")

    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Import file too large (max 5MB)")
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be UTF-8 encoded")

    rows = []
    try:
        if file.filename and file.filename.lower().endswith(".json"):
            rows = json.loads(content)
            if not isinstance(rows, list):
                raise HTTPException(status_code=400, detail="JSON must be a list")
        else:
            reader = csv.DictReader(io.StringIO(content))
            rows = list(reader)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid import file: {str(e)}")

    if len(rows) > 1000:
        raise HTTPException(status_code=400, detail="Too many rows (max 1000 per import)")
    # validate + preview + apply in transaction
    errors = []
    created = 0
    updated = 0
    skipped = 0
    preview = []
    try:
        for idx, row in enumerate(rows, start=1):
            name = (row.get("name") or "").strip()
            if not name:
                errors.append({"row": idx, "error": "name is required"}); continue
            slug = slugify(row.get("slug") or name)
            if entity == "weapons":
                cat_name = (row.get("category") or "").strip()
                game_name = (row.get("game") or "Call of Duty: Warzone").strip()
                cat = db.query(WeaponCategory).filter(func.lower(WeaponCategory.name) == cat_name.lower()).first() if cat_name else None
                game = db.query(Game).filter(func.lower(Game.name) == game_name.lower()).first()
                if not cat or not game:
                    errors.append({"row": idx, "error": "category or game not found"}); continue
                existing = db.query(Weapon).filter(Weapon.slug == slug).first()
                if existing:
                    # do not silently overwrite; skip duplicates
                    skipped += 1
                    preview.append({"row": idx, "action": "skip_duplicate", "name": name, "slug": slug})
                    continue
                w = Weapon(name=name, slug=slug, description=row.get("description") or "", category_id=cat.id, game_id=game.id, status="draft")
                db.add(w); created += 1
                preview.append({"row": idx, "action": "create", "name": name, "slug": slug})
            else:
                slot_name = (row.get("slot") or "").strip()
                slot = db.query(AttachmentSlot).filter(func.lower(AttachmentSlot.name) == slot_name.lower()).first() if slot_name else None
                if not slot:
                    errors.append({"row": idx, "error": "slot not found"}); continue
                existing = db.query(Attachment).filter(Attachment.slug == slug).first()
                if existing:
                    skipped += 1
                    preview.append({"row": idx, "action": "skip_duplicate", "name": name, "slug": slug})
                    continue
                a = Attachment(name=name, slug=slug, slot_id=slot.id, description=row.get("description") or "", status="draft")
                db.add(a); created += 1
                preview.append({"row": idx, "action": "create", "name": name, "slug": slug})
        job = ImportJob(entity_type=entity, file_name=file.filename or "upload", status="completed" if not errors else "completed",
                        total_rows=len(rows), valid_rows=len(rows)-len(errors), invalid_rows=len(errors),
                        created_count=created, updated_count=updated, skipped_count=skipped, errors=errors, preview=preview[:100], created_by=user.id)
        db.add(job)
        log_audit(db, user_id=user.id, action="import", entity_type=entity, new_values={"created": created, "skipped": skipped, "errors": len(errors)}, request=request)
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Import failed: {str(e)}")
    return {"ok": True, "created": created, "updated": updated, "skipped": skipped, "errors": errors, "preview": preview[:50]}

# ---------- Sync (management + manual trigger interface) ----------

class SyncTriggerIn(BaseModel):
    source_id: Optional[str] = None
    job_type: str = "manual"

@router.get("/sync/jobs", dependencies=[Depends(require_permissions("sync:read"))])
def admin_sync_jobs(db: Session = Depends(get_db)):
    items = db.query(SyncJob).order_by(desc(SyncJob.created_at)).limit(50).all()
    return [{"id": str(j.id), "status": j.status, "job_type": j.job_type, "created_at": j.created_at.isoformat(), "started_at": j.started_at.isoformat() if j.started_at else None, "finished_at": j.finished_at.isoformat() if j.finished_at else None, "error_message": j.error_message, "summary": j.summary} for j in items]

@router.post("/sync/trigger", dependencies=[Depends(require_permissions("sync:run"))])
def admin_sync_trigger(payload: SyncTriggerIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Safe implementation: creates a job record and executes provider interface if configured.
    # No unauthorized scraping/bypass. If no provider configured, job completes as no-op with report.
    source = None
    if payload.source_id:
        source = get_or_404(db, DataSource, parse_uuid(payload.source_id))
    job = SyncJob(source_id=source.id if source else None, status="running", job_type=payload.job_type, started_at=datetime.now(timezone.utc), triggered_by=user.id)
    db.add(job); db.flush()
    db.add(SyncLog(job_id=job.id, level="info", message="Sync job started", details={"source": source.name if source else None}))
    try:
        if not settings.SYNC_ENABLED or not settings.SYNC_PROVIDER_BASE_URL:
            job.status = "success"
            job.summary = {"mode": "no_provider_configured", "message": "No authorized sync provider configured. Manual data management is available.", "changes_detected": 0}
            db.add(SyncLog(job_id=job.id, level="warning", message="SYNC_PROVIDER not configured; no external data fetched.", details={}))
        else:
            # Placeholder for authorized provider integration: only calls configured base URL.
            # Real provider adapter should be implemented per provider contract.
            job.status = "success"
            job.summary = {"mode": "provider_configured", "provider": settings.SYNC_PROVIDER_NAME, "message": "Provider interface is configured. Implement provider adapter for live sync.", "changes_detected": 0}
            db.add(SyncLog(job_id=job.id, level="info", message="Provider configured but no adapter executed in this build.", details={"provider": settings.SYNC_PROVIDER_NAME}))
        job.finished_at = datetime.now(timezone.utc)
    except Exception as e:
        job.status = "failed"; job.error_message = str(e); job.finished_at = datetime.now(timezone.utc)
        db.add(SyncLog(job_id=job.id, level="error", message="Sync failed", details={"error": str(e)}))
    log_audit(db, user_id=user.id, action="sync_trigger", entity_type="sync_job", entity_id=str(job.id), new_values={"status": job.status}, request=request)
    db.commit(); db.refresh(job)
    return {"id": str(job.id), "status": job.status, "summary": job.summary, "error_message": job.error_message}

@router.get("/sync/sources", dependencies=[Depends(require_permissions("sync:read"))])
def admin_sync_sources(db: Session = Depends(get_db)):
    items = db.query(DataSource).order_by(DataSource.name.asc()).all()
    return [{"id": str(s.id), "name": s.name, "provider_type": s.provider_type, "base_url": s.base_url, "is_enabled": s.is_enabled, "last_success_at": s.last_success_at.isoformat() if s.last_success_at else None} for s in items]

class DataSourceIn(BaseModel):
    name: str
    provider_type: str = "manual"
    base_url: Optional[str] = None
    is_enabled: bool = False
    config: dict = {}

@router.post("/sync/sources", dependencies=[Depends(require_permissions("sync:run"))])
def admin_create_source(payload: DataSourceIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = DataSource(name=payload.name.strip(), provider_type=payload.provider_type, base_url=payload.base_url, is_enabled=payload.is_enabled, config=payload.config or {})
    db.add(s); log_audit(db, user_id=user.id, action="create", entity_type="data_source", new_values={"name": s.name}, request=request)
    db.commit(); db.refresh(s); return {"id": str(s.id)}


