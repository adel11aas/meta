import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    String, Text, Integer, Float, Boolean, DateTime, ForeignKey, UniqueConstraint,
    Index, JSON, Enum as SAEnum
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.base import TimestampMixin, SoftDeleteMixin, PublishMixin, uuid_pk, utcnow


# -------------------- Auth / RBAC --------------------

class Role(Base, TimestampMixin):
    __tablename__ = "roles"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)  # super_admin, admin, editor, data_analyst, moderator
    description: Mapped[str] = mapped_column(String(255), default="")
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    permissions = relationship("Permission", secondary="role_permissions", back_populates="roles")
    users = relationship("User", secondary="user_roles", back_populates="roles")


class Permission(Base, TimestampMixin):
    __tablename__ = "permissions"
    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)  # e.g. weapons:create
    description: Mapped[str] = mapped_column(String(255), default="")

    roles = relationship("Role", secondary="role_permissions", back_populates="permissions")


class RolePermission(Base):
    __tablename__ = "role_permissions"
    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True)
    permission_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True)


class User(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = uuid_pk()
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mfa_secret: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_login_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    roles = relationship("Role", secondary="user_roles", back_populates="users")
    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")


class UserRole(Base):
    __tablename__ = "user_roles"
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True)


class UserSession(Base, TimestampMixin):
    __tablename__ = "sessions"
    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    csrf_token: Mapped[str] = mapped_column(String(128), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    user = relationship("User", back_populates="sessions")


# -------------------- Core content --------------------

class Game(Base, TimestampMixin):
    __tablename__ = "games"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(140), unique=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    versions = relationship("GameVersion", back_populates="game", cascade="all, delete-orphan")


class GameVersion(Base, TimestampMixin):
    __tablename__ = "game_versions"
    id: Mapped[uuid.UUID] = uuid_pk()
    game_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("games.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)  # e.g. MW3/WZ S3
    slug: Mapped[str] = mapped_column(String(140), nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    game = relationship("Game", back_populates="versions")
    __table_args__ = (UniqueConstraint("game_id", "slug", name="uq_game_version_slug"),)


class Season(Base, TimestampMixin):
    __tablename__ = "seasons"
    id: Mapped[uuid.UUID] = uuid_pk()
    game_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("games.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(140), nullable=False)
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (UniqueConstraint("game_id", "slug", name="uq_season_slug"),)


class WeaponCategory(Base, TimestampMixin):
    __tablename__ = "weapon_categories"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class Weapon(Base, TimestampMixin, SoftDeleteMixin, PublishMixin):
    __tablename__ = "weapons"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(170), unique=True, index=True, nullable=False)
    internal_id: Mapped[Optional[str]] = mapped_column(String(120), unique=True, nullable=True)
    description: Mapped[str] = mapped_column(Text, default="")
    category_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("weapon_categories.id", ondelete="RESTRICT"), nullable=False)
    game_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("games.id", ondelete="RESTRICT"), nullable=False)
    game_version_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("game_versions.id", ondelete="SET NULL"), nullable=True)
    season_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("seasons.id", ondelete="SET NULL"), nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    icon_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    manufacturer: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    unlock_requirements: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    release_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    rarity: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    category = relationship("WeaponCategory")
    game = relationship("Game")
    season = relationship("Season")
    stats = relationship("WeaponStatistic", back_populates="weapon", cascade="all, delete-orphan")
    meta_entries = relationship("MetaRanking", back_populates="weapon", cascade="all, delete-orphan")
    compatibilities = relationship("WeaponCompatibility", back_populates="weapon", cascade="all, delete-orphan")

    __table_args__ = (Index("ix_weapons_category_game", "category_id", "game_id"),)


class AttachmentSlot(Base, TimestampMixin):
    __tablename__ = "attachment_slots"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class Attachment(Base, TimestampMixin, SoftDeleteMixin, PublishMixin):
    __tablename__ = "attachments"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(170), unique=True, index=True, nullable=False)
    slot_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("attachment_slots.id", ondelete="RESTRICT"), nullable=False)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    description: Mapped[str] = mapped_column(Text, default="")
    unlock_requirements: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    advantages: Mapped[list] = mapped_column(JSON, default=list)
    disadvantages: Mapped[list] = mapped_column(JSON, default=list)
    stat_effects: Mapped[dict] = mapped_column(JSON, default=dict)  # e.g. {"ads_speed_ms": -20}

    slot = relationship("AttachmentSlot")
    compatibilities = relationship("WeaponCompatibility", back_populates="attachment", cascade="all, delete-orphan")


class WeaponCompatibility(Base, TimestampMixin):
    __tablename__ = "weapon_compatibility"
    id: Mapped[uuid.UUID] = uuid_pk()
    weapon_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("weapons.id", ondelete="CASCADE"), nullable=False)
    attachment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("attachments.id", ondelete="CASCADE"), nullable=False)

    weapon = relationship("Weapon", back_populates="compatibilities")
    attachment = relationship("Attachment", back_populates="compatibilities")
    __table_args__ = (UniqueConstraint("weapon_id", "attachment_id", name="uq_weapon_attachment"),)


class StatisticVersion(Base, TimestampMixin):
    __tablename__ = "statistic_versions"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(120), nullable=False)  # e.g. Season 3 Reloaded
    patch_label: Mapped[str] = mapped_column(String(120), nullable=False)
    effective_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    source: Mapped[str] = mapped_column(String(255), default="manual")
    notes: Mapped[str] = mapped_column(Text, default="")


class WeaponStatistic(Base, TimestampMixin):
    __tablename__ = "weapon_statistics"
    id: Mapped[uuid.UUID] = uuid_pk()
    weapon_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("weapons.id", ondelete="CASCADE"), index=True, nullable=False)
    version_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("statistic_versions.id", ondelete="SET NULL"), nullable=True)
    game_version_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("game_versions.id", ondelete="SET NULL"), nullable=True)
    patch_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("patches.id", ondelete="SET NULL"), nullable=True)

    damage: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    headshot_multiplier: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    headshot_damage: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    body_damage: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    limb_damage: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fire_rate_rpm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    bullet_velocity_mps: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    damage_ranges: Mapped[dict] = mapped_column(JSON, default=dict)  # {"0-20m": 30}
    recoil_pattern: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    recoil_control: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    reload_time_s: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ads_time_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    sprint_to_fire_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    mobility: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    magazine_size: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    ammo_capacity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    ttk_notes: Mapped[str] = mapped_column(Text, default="")

    source: Mapped[str] = mapped_column(String(255), default="manual")
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    effective_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    weapon = relationship("Weapon", back_populates="stats")

    __table_args__ = (Index("ix_weapon_stats_weapon_current", "weapon_id", "is_current"),)
