from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, func, desc
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models import (
    Weapon, WeaponCategory, WeaponStatistic, Attachment, AttachmentSlot, WeaponCompatibility,
    Loadout, LoadoutAttachment, MetaRanking, Player, Team, PlayerSetting, News, NewsCategory, Patch, Game, Season
)
from app.utils.common import paged_response, paginate

router = APIRouter(prefix="/public", tags=["public"])


def weapon_to_card(w: Weapon, current_stat=None, meta=None):
    return {
        "id": str(w.id),
        "name": w.name,
        "slug": w.slug,
        "description": w.description,
        "image_url": w.image_url,
        "icon_url": w.icon_url,
        "category": {"id": str(w.category.id), "name": w.category.name, "slug": w.category.slug} if w.category else None,
        "game": {"id": str(w.game.id), "name": w.game.name, "slug": w.game.slug} if w.game else None,
        "season": {"id": str(w.season.id), "name": w.season.name, "slug": w.season.slug} if w.season else None,
        "status": w.status,
        "published_at": w.published_at.isoformat() if w.published_at else None,
        "meta": {"tier": meta.tier, "rank_position": meta.rank_position, "meta_score": meta.meta_score, "popularity": meta.popularity} if meta else None,
        "stats": stat_to_dict(current_stat) if current_stat else None,
    }


def stat_to_dict(s: WeaponStatistic):
    return {
        "id": str(s.id),
        "damage": s.damage,
        "headshot_multiplier": s.headshot_multiplier,
        "headshot_damage": s.headshot_damage,
        "body_damage": s.body_damage,
        "limb_damage": s.limb_damage,
        "fire_rate_rpm": s.fire_rate_rpm,
        "bullet_velocity_mps": s.bullet_velocity_mps,
        "damage_ranges": s.damage_ranges or {},
        "recoil_pattern": s.recoil_pattern,
        "recoil_control": s.recoil_control,
        "reload_time_s": s.reload_time_s,
        "ads_time_ms": s.ads_time_ms,
        "sprint_to_fire_ms": s.sprint_to_fire_ms,
        "mobility": s.mobility,
        "magazine_size": s.magazine_size,
        "ammo_capacity": s.ammo_capacity,
        "ttk_notes": s.ttk_notes,
        "source": s.source,
        "verified": s.verified,
        "is_current": s.is_current,
        "effective_date": s.effective_date.isoformat() if s.effective_date else None,
    }


def _current_stat_map(db: Session, weapon_ids: List[UUID]):
    if not weapon_ids:
        return {}
    rows = (
        db.query(WeaponStatistic)
        .filter(WeaponStatistic.weapon_id.in_(weapon_ids), WeaponStatistic.is_current == True)
        .order_by(WeaponStatistic.effective_date.desc())
        .all()
    )
    out = {}
    for r in rows:
        if r.weapon_id not in out:
            out[r.weapon_id] = r
    return out


def _current_meta_map(db: Session, weapon_ids: List[UUID]):
    if not weapon_ids:
        return {}
    rows = db.query(MetaRanking).filter(MetaRanking.weapon_id.in_(weapon_ids), MetaRanking.is_current == True, MetaRanking.status == "published").all()
    return {r.weapon_id: r for r in rows}


@router.get("/home")
def home(db: Session = Depends(get_db)):
    weapons = (
        db.query(Weapon).options(joinedload(Weapon.category), joinedload(Weapon.game), joinedload(Weapon.season))
        .filter(Weapon.status == "published", Weapon.is_archived == False)
        .order_by(desc(Weapon.updated_at)).limit(8).all()
    )
    wids = [w.id for w in weapons]
    stat_map = _current_stat_map(db, wids)
    meta_map = _current_meta_map(db, wids)

    meta_rows = (
        db.query(MetaRanking).options(joinedload(MetaRanking.weapon).joinedload(Weapon.category))
        .filter(MetaRanking.is_current == True, MetaRanking.status == "published")
        .order_by(MetaRanking.rank_position.asc()).limit(10).all()
    )
    meta_weapon_ids = [m.weapon_id for m in meta_rows]
    meta_stat_map = _current_stat_map(db, meta_weapon_ids)

    news = (
        db.query(News).options(joinedload(News.category), joinedload(News.author))
        .filter(News.status == "published", News.is_archived == False)
        .order_by(desc(News.published_at)).limit(6).all()
    )
    players = (
        db.query(Player).options(joinedload(Player.team))
        .filter(Player.status == "published", Player.is_archived == False)
        .order_by(desc(Player.updated_at)).limit(6).all()
    )
    loadouts = (
        db.query(Loadout).options(joinedload(Loadout.weapon))
        .filter(Loadout.status == "published", Loadout.is_archived == False)
        .order_by(desc(Loadout.is_featured), desc(Loadout.updated_at)).limit(6).all()
    )
    patches = db.query(Patch).filter(Patch.status == "published").order_by(desc(Patch.release_date)).limit(4).all()

    return {
        "featured_weapons": [weapon_to_card(w, stat_map.get(w.id), meta_map.get(w.id)) for w in weapons],
        "meta_weapons": [
            {
                "tier": m.tier, "rank_position": m.rank_position, "meta_score": m.meta_score, "popularity": m.popularity,
                "weapon": weapon_to_card(m.weapon, meta_stat_map.get(m.weapon_id), m) if m.weapon else None,
            } for m in meta_rows if m.weapon and m.weapon.status == "published" and not m.weapon.is_archived
        ],
        "latest_news": [news_to_dict(n) for n in news],
        "latest_patches": [patch_to_dict(p) for p in patches],
        "top_players": [player_to_card(p) for p in players],
        "popular_loadouts": [loadout_to_card(l) for l in loadouts],
    }


def news_to_dict(n: News):
    return {
        "id": str(n.id), "title": n.title, "slug": n.slug, "excerpt": n.excerpt,
        "cover_image_url": n.cover_image_url, "status": n.status,
        "published_at": n.published_at.isoformat() if n.published_at else None,
        "scheduled_at": n.scheduled_at.isoformat() if n.scheduled_at else None,
        "category": {"id": str(n.category.id), "name": n.category.name, "slug": n.category.slug} if n.category else None,
        "author": {"id": str(n.author.id), "name": n.author.name} if n.author else None,
    }


def patch_to_dict(p: Patch):
    return {
        "id": str(p.id), "title": p.title, "slug": p.slug, "version_label": p.version_label,
        "summary": p.summary, "release_date": p.release_date.isoformat() if p.release_date else None,
        "status": p.status,
    }


def player_to_card(p: Player):
    return {
        "id": str(p.id), "display_name": p.display_name, "slug": p.slug, "username": p.username,
        "avatar_url": p.avatar_url, "country": p.country, "platform": p.platform,
        "input_device": p.input_device, "is_verified": p.is_verified,
        "team": {"id": str(p.team.id), "name": p.team.name, "slug": p.team.slug} if p.team else None,
    }


def loadout_to_card(l: Loadout):
    return {
        "id": str(l.id), "name": l.name, "slug": l.slug, "share_code": l.share_code,
        "playstyle": l.playstyle, "is_featured": l.is_featured, "rank_position": l.rank_position,
        "community_rating": l.community_rating, "rating_count": l.rating_count,
        "weapon": {"id": str(l.weapon.id), "name": l.weapon.name, "slug": l.weapon.slug} if l.weapon else None,
    }


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    cats = db.query(WeaponCategory).order_by(WeaponCategory.sort_order.asc(), WeaponCategory.name.asc()).all()
    return [{"id": str(c.id), "name": c.name, "slug": c.slug} for c in cats]


@router.get("/weapons")
def list_weapons(
    db: Session = Depends(get_db),
    q: Optional[str] = None,
    category: Optional[str] = None,
    game: Optional[str] = None,
    season: Optional[str] = None,
    tier: Optional[str] = None,
    sort: str = "updated",
    page: int = 1,
    page_size: int = 24,
):
    page, page_size, offset = paginate(page, page_size)
    query = (
        db.query(Weapon)
        .options(joinedload(Weapon.category), joinedload(Weapon.game), joinedload(Weapon.season))
        .filter(Weapon.status == "published", Weapon.is_archived == False)
    )
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Weapon.name.ilike(like), Weapon.description.ilike(like)))
    if category:
        query = query.join(WeaponCategory, Weapon.category_id == WeaponCategory.id).filter(WeaponCategory.slug == category)
    if game:
        query = query.join(Game, Weapon.game_id == Game.id).filter(Game.slug == game)
    if season:
        query = query.join(Season, Weapon.season_id == Season.id).filter(Season.slug == season)
    if tier:
        query = query.join(MetaRanking, (MetaRanking.weapon_id == Weapon.id) & (MetaRanking.is_current == True) & (MetaRanking.status == "published")).filter(MetaRanking.tier == tier.upper())

    if sort == "name":
        query = query.order_by(Weapon.name.asc())
    elif sort == "popularity":
        # join meta if not already; simple approach: order by updated fallback
        query = query.outerjoin(MetaRanking, (MetaRanking.weapon_id == Weapon.id) & (MetaRanking.is_current == True)).order_by(desc(MetaRanking.popularity), desc(Weapon.updated_at))
    else:
        query = query.order_by(desc(Weapon.updated_at))

    total = query.count()
    items = query.offset(offset).limit(page_size).all()
    wids = [w.id for w in items]
    stat_map = _current_stat_map(db, wids)
    meta_map = _current_meta_map(db, wids)
    return paged_response([weapon_to_card(w, stat_map.get(w.id), meta_map.get(w.id)) for w in items], total, page, page_size)

@router.get("/weapons/{slug}")
def get_weapon(slug: str, db: Session = Depends(get_db)):
    w = (
        db.query(Weapon)
        .options(joinedload(Weapon.category), joinedload(Weapon.game), joinedload(Weapon.season))
        .filter(Weapon.slug == slug, Weapon.status == "published", Weapon.is_archived == False)
        .first()
    )
    if not w:
        raise HTTPException(status_code=404, detail="Weapon not found")
    stats = (
        db.query(WeaponStatistic)
        .filter(WeaponStatistic.weapon_id == w.id)
        .order_by(desc(WeaponStatistic.is_current), desc(WeaponStatistic.effective_date))
        .all()
    )
    current = next((s for s in stats if s.is_current), (stats[0] if stats else None))
    meta = db.query(MetaRanking).filter(MetaRanking.weapon_id == w.id, MetaRanking.is_current == True, MetaRanking.status == "published").first()
    compat = (
        db.query(WeaponCompatibility)
        .options(joinedload(WeaponCompatibility.attachment).joinedload(Attachment.slot))
        .filter(WeaponCompatibility.weapon_id == w.id)
        .all()
    )
    attachments = []
    for c in compat:
        a = c.attachment
        if a and a.status == "published" and not a.is_archived:
            attachments.append({
                "id": str(a.id), "name": a.name, "slug": a.slug,
                "slot": {"id": str(a.slot.id), "name": a.slot.name, "slug": a.slot.slug} if a.slot else None,
                "image_url": a.image_url, "description": a.description,
                "advantages": a.advantages or [], "disadvantages": a.disadvantages or [],
                "stat_effects": a.stat_effects or {}, "unlock_requirements": a.unlock_requirements,
            })
    loadouts = (
        db.query(Loadout).filter(Loadout.weapon_id == w.id, Loadout.status == "published", Loadout.is_archived == False)
        .order_by(desc(Loadout.is_featured), desc(Loadout.community_rating)).limit(10).all()
    )
    # related weapons (same category)
    related = (
        db.query(Weapon).options(joinedload(Weapon.category), joinedload(Weapon.game), joinedload(Weapon.season))
        .filter(Weapon.category_id == w.category_id, Weapon.id != w.id, Weapon.status == "published", Weapon.is_archived == False)
        .limit(6).all()
    )
    rel_ids = [r.id for r in related]
    rel_stats = _current_stat_map(db, rel_ids)
    rel_meta = _current_meta_map(db, rel_ids)

    return {
        "weapon": weapon_to_card(w, current, meta),
        "current_stats": stat_to_dict(current) if current else None,
        "stats_history": [stat_to_dict(s) for s in stats],
        "meta": {"tier": meta.tier, "rank_position": meta.rank_position, "meta_score": meta.meta_score, "popularity": meta.popularity, "notes": meta.notes} if meta else None,
        "attachments": attachments,
        "loadouts": [loadout_to_card(l) for l in loadouts],
        "related_weapons": [weapon_to_card(r, rel_stats.get(r.id), rel_meta.get(r.id)) for r in related],
    }


@router.get("/attachments")
def list_attachments(
    db: Session = Depends(get_db),
    q: Optional[str] = None,
    slot: Optional[str] = None,
    weapon_slug: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
):
    page, page_size, offset = paginate(page, page_size)
    query = db.query(Attachment).options(joinedload(Attachment.slot)).filter(Attachment.status == "published", Attachment.is_archived == False)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(Attachment.name.ilike(like))
    if slot:
        query = query.join(AttachmentSlot, Attachment.slot_id == AttachmentSlot.id).filter(AttachmentSlot.slug == slot)
    if weapon_slug:
        query = query.join(WeaponCompatibility, WeaponCompatibility.attachment_id == Attachment.id).join(Weapon, Weapon.id == WeaponCompatibility.weapon_id).filter(Weapon.slug == weapon_slug)
    query = query.order_by(Attachment.name.asc())
    total = query.count()
    items = query.offset(offset).limit(page_size).all()
    return paged_response([
        {
            "id": str(a.id), "name": a.name, "slug": a.slug,
            "slot": {"id": str(a.slot.id), "name": a.slot.name, "slug": a.slot.slug} if a.slot else None,
            "image_url": a.image_url, "description": a.description,
            "advantages": a.advantages or [], "disadvantages": a.disadvantages or [],
            "stat_effects": a.stat_effects or {}, "unlock_requirements": a.unlock_requirements,
        } for a in items
    ], total, page, page_size)


@router.get("/attachment-slots")
def list_attachment_slots(db: Session = Depends(get_db)):
    slots = db.query(AttachmentSlot).order_by(AttachmentSlot.sort_order.asc(), AttachmentSlot.name.asc()).all()
    return [{"id": str(s.id), "name": s.name, "slug": s.slug, "sort_order": s.sort_order} for s in slots]


@router.get("/loadouts")
def list_loadouts(db: Session = Depends(get_db), weapon_slug: Optional[str] = None, page: int = 1, page_size: int = 24):
    page, page_size, offset = paginate(page, page_size)
    query = db.query(Loadout).options(joinedload(Loadout.weapon)).filter(Loadout.status == "published", Loadout.is_archived == False)
    if weapon_slug:
        query = query.join(Weapon, Weapon.id == Loadout.weapon_id).filter(Weapon.slug == weapon_slug)
    query = query.order_by(desc(Loadout.is_featured), desc(Loadout.community_rating), desc(Loadout.updated_at))
    total = query.count()
    items = query.offset(offset).limit(page_size).all()
    return paged_response([loadout_to_card(l) for l in items], total, page, page_size)


@router.get("/loadouts/{slug}")
def get_loadout(slug: str, db: Session = Depends(get_db)):
    l = (
        db.query(Loadout).options(joinedload(Loadout.weapon))
        .filter(Loadout.slug == slug, Loadout.status == "published", Loadout.is_archived == False)
        .first()
    )
    if not l:
        # try share code
        l = db.query(Loadout).options(joinedload(Loadout.weapon)).filter(Loadout.share_code == slug, Loadout.status == "published", Loadout.is_archived == False).first()
    if not l:
        raise HTTPException(status_code=404, detail="Loadout not found")
    las = db.query(LoadoutAttachment).options(joinedload(LoadoutAttachment.attachment), joinedload(LoadoutAttachment.slot)).filter(LoadoutAttachment.loadout_id == l.id).all()
    atts = []
    for la in las:
        a = la.attachment
        atts.append({
            "id": str(a.id), "name": a.name, "slug": a.slug,
            "slot": {"id": str(la.slot.id), "name": la.slot.name, "slug": la.slot.slug} if la.slot else None,
            "stat_effects": a.stat_effects or {},
        })
    return {
        **loadout_to_card(l),
        "description": l.description,
        "perks": l.perks or [],
        "equipment": l.equipment or [],
        "attachments": atts,
    }


@router.get("/meta")
def get_meta(db: Session = Depends(get_db)):
    rows = (
        db.query(MetaRanking).options(joinedload(MetaRanking.weapon).joinedload(Weapon.category))
        .filter(MetaRanking.is_current == True, MetaRanking.status == "published")
        .order_by(MetaRanking.rank_position.asc())
        .all()
    )
    wids = [r.weapon_id for r in rows]
    stat_map = _current_stat_map(db, wids)
    tiers = {"S": [], "A": [], "B": [], "C": [], "D": []}
    for r in rows:
        if not r.weapon or r.weapon.status != "published" or r.weapon.is_archived:
            continue
        tiers.setdefault(r.tier, []).append({
            "id": str(r.id),
            "tier": r.tier,
            "rank_position": r.rank_position,
            "meta_score": r.meta_score,
            "popularity": r.popularity,
            "notes": r.notes,
            "updated_at": r.updated_at.isoformat() if r.updated_at else None,
            "weapon": weapon_to_card(r.weapon, stat_map.get(r.weapon_id), r),
        })
    return {"tiers": tiers, "updated_at": max([r.updated_at for r in rows]).isoformat() if rows else None}


@router.get("/players")
def list_players(db: Session = Depends(get_db), q: Optional[str] = None, page: int = 1, page_size: int = 24):
    page, page_size, offset = paginate(page, page_size)
    query = db.query(Player).options(joinedload(Player.team)).filter(Player.status == "published", Player.is_archived == False)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Player.display_name.ilike(like), Player.username.ilike(like)))
    query = query.order_by(desc(Player.is_verified), Player.display_name.asc())
    total = query.count()
    items = query.offset(offset).limit(page_size).all()
    return paged_response([player_to_card(p) for p in items], total, page, page_size)


@router.get("/players/{slug}")
def get_player(slug: str, db: Session = Depends(get_db)):
    p = (
        db.query(Player).options(joinedload(Player.team), joinedload(Player.settings))
        .filter(Player.slug == slug, Player.status == "published", Player.is_archived == False)
        .first()
    )
    if not p:
        raise HTTPException(status_code=404, detail="Player not found")
    return {
        **player_to_card(p),
        "bio": p.bio,
        "social_links": p.social_links or {},
        "source_url": p.source_url,
        "settings": [
            {
                "id": str(s.id),
                "setting_type": s.setting_type,
                "horizontal_sensitivity": s.horizontal_sensitivity,
                "vertical_sensitivity": s.vertical_sensitivity,
                "ads_sensitivity": s.ads_sensitivity,
                "aim_response_curve": s.aim_response_curve,
                "deadzone": s.deadzone,
                "button_layout": s.button_layout,
                "mouse_dpi": s.mouse_dpi,
                "mouse_sensitivity": s.mouse_sensitivity,
                "ads_multiplier": s.ads_multiplier,
                "polling_rate": s.polling_rate,
                "keybinds": s.keybinds or {},
                "fov": s.fov,
                "graphics": s.graphics or {},
                "audio": s.audio or {},
                "source_url": s.source_url,
                "verified": s.verified,
            } for s in p.settings
        ],
    }


@router.get("/news")
def list_news(db: Session = Depends(get_db), q: Optional[str] = None, category: Optional[str] = None, page: int = 1, page_size: int = 20):
    page, page_size, offset = paginate(page, page_size)
    query = db.query(News).options(joinedload(News.category), joinedload(News.author)).filter(News.status == "published", News.is_archived == False)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(News.title.ilike(like), News.excerpt.ilike(like), News.content.ilike(like)))
    if category:
        query = query.join(NewsCategory, News.category_id == NewsCategory.id).filter(NewsCategory.slug == category)
    query = query.order_by(desc(News.published_at))
    total = query.count()
    items = query.offset(offset).limit(page_size).all()
    return paged_response([news_to_dict(n) for n in items], total, page, page_size)


@router.get("/news/{slug}")
def get_news(slug: str, db: Session = Depends(get_db)):
    n = db.query(News).options(joinedload(News.category), joinedload(News.author)).filter(News.slug == slug, News.status == "published", News.is_archived == False).first()
    if not n:
        raise HTTPException(status_code=404, detail="Article not found")
    return {**news_to_dict(n), "content": n.content, "related_weapon_ids": n.related_weapon_ids or []}


@router.get("/patches")
def list_patches(db: Session = Depends(get_db), page: int = 1, page_size: int = 20):
    page, page_size, offset = paginate(page, page_size)
    query = db.query(Patch).filter(Patch.status == "published").order_by(desc(Patch.release_date))
    total = query.count()
    items = query.offset(offset).limit(page_size).all()
    return paged_response([patch_to_dict(p) for p in items], total, page, page_size)


@router.get("/search")
def search(db: Session = Depends(get_db), q: str = Query(..., min_length=1), limit: int = 10):
    like = f"%{q.strip()}%"
    limit = min(max(limit, 1), 25)
    weapons = db.query(Weapon).filter(Weapon.status == "published", Weapon.is_archived == False, Weapon.name.ilike(like)).limit(limit).all()
    attachments = db.query(Attachment).filter(Attachment.status == "published", Attachment.is_archived == False, Attachment.name.ilike(like)).limit(limit).all()
    players = db.query(Player).filter(Player.status == "published", Player.is_archived == False, or_(Player.display_name.ilike(like), Player.username.ilike(like))).limit(limit).all()
    news = db.query(News).filter(News.status == "published", News.is_archived == False, News.title.ilike(like)).limit(limit).all()
    loadouts = db.query(Loadout).filter(Loadout.status == "published", Loadout.is_archived == False, Loadout.name.ilike(like)).limit(limit).all()
    return {
        "weapons": [{"id": str(w.id), "name": w.name, "slug": w.slug, "type": "weapon"} for w in weapons],
        "attachments": [{"id": str(a.id), "name": a.name, "slug": a.slug, "type": "attachment"} for a in attachments],
        "players": [{"id": str(p.id), "name": p.display_name, "slug": p.slug, "type": "player"} for p in players],
        "news": [{"id": str(n.id), "name": n.title, "slug": n.slug, "type": "news"} for n in news],
        "loadouts": [{"id": str(l.id), "name": l.name, "slug": l.slug, "type": "loadout"} for l in loadouts],
    }


@router.get("/compare")
def compare_weapons(ids: str = Query(..., description="Comma-separated weapon UUIDs or slugs"), db: Session = Depends(get_db)):
    parts = [p.strip() for p in ids.split(",") if p.strip()][:4]
    if len(parts) < 2:
        raise HTTPException(status_code=400, detail="Provide at least 2 weapon ids/slugs")
    weapons = []
    for p in parts:
        qf = db.query(Weapon).options(joinedload(Weapon.category), joinedload(Weapon.game), joinedload(Weapon.season)).filter(Weapon.status == "published", Weapon.is_archived == False)
        if len(p) == 36:
            try:
                w = qf.filter(or_(Weapon.slug == p, Weapon.id == UUID(p))).first()
            except Exception:
                w = qf.filter(Weapon.slug == p).first()
        else:
            w = qf.filter(Weapon.slug == p).first()
        if w:
            weapons.append(w)
    wids = [w.id for w in weapons]
    stat_map = _current_stat_map(db, wids)
    meta_map = _current_meta_map(db, wids)
    result = []
    for w in weapons:
        s = stat_map.get(w.id)
        item = weapon_to_card(w, s, meta_map.get(w.id))
        # compute simple TTK estimate if possible (documented assumption)
        ttk = None
        assumption = None
        if s and s.damage and s.fire_rate_rpm and s.damage > 0 and s.fire_rate_rpm > 0:
            shots_to_kill = 0
            # assume 150 HP base (Warzone-like) as documented assumption; only indicative
            hp = 150
            shots_to_kill = -(-int(hp) // int(s.damage))  # ceil
            if shots_to_kill < 1:
                shots_to_kill = 1
            ttk = round((shots_to_kill - 1) * (60.0 / s.fire_rate_rpm) * 1000, 1)
            assumption = "Indicative TTK assumes 150 HP and no plates; uses current damage/fire rate only."
        item["ttk_ms_estimate"] = ttk
        item["ttk_assumption"] = assumption
        result.append(item)
    return {"weapons": result}

