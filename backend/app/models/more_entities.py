import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    String, Text, Integer, Float, Boolean, DateTime, ForeignKey, UniqueConstraint,
    Index, JSON
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.base import TimestampMixin, SoftDeleteMixin, PublishMixin, uuid_pk, utcnow


# -------------------- Loadouts --------------------

class Perk(Base, TimestampMixin):
    __tablename__ = "perks"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    slot: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # perk1/perk2/perk3
    description: Mapped[str] = mapped_column(Text, default="")


class Equipment(Base, TimestampMixin):
    __tablename__ = "equipment"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    type: Mapped[str] = mapped_column(String(50), default="tactical")  # tactical/lethal/field
    description: Mapped[str] = mapped_column(Text, default="")


class Loadout(Base, TimestampMixin, SoftDeleteMixin, PublishMixin):
    __tablename__ = "loadouts"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(170), unique=True, index=True, nullable=False)
    weapon_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("weapons.id", ondelete="CASCADE"), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    playstyle: Mapped[str] = mapped_column(String(120), default="")
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rank_position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    perks: Mapped[list] = mapped_column(JSON, default=list)  # list of perk names/ids for simplicity
    equipment: Mapped[list] = mapped_column(JSON, default=list)
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    share_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    community_rating: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    rating_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    weapon = relationship("Weapon")
    attachments = relationship("LoadoutAttachment", back_populates="loadout", cascade="all, delete-orphan")


class LoadoutAttachment(Base, TimestampMixin):
    __tablename__ = "loadout_attachments"
    id: Mapped[uuid.UUID] = uuid_pk()
    loadout_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("loadouts.id", ondelete="CASCADE"), nullable=False)
    attachment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("attachments.id", ondelete="RESTRICT"), nullable=False)
    slot_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("attachment_slots.id", ondelete="RESTRICT"), nullable=False)

    loadout = relationship("Loadout", back_populates="attachments")
    attachment = relationship("Attachment")
    slot = relationship("AttachmentSlot")
    __table_args__ = (UniqueConstraint("loadout_id", "slot_id", name="uq_loadout_slot"),)


# -------------------- Meta --------------------

class MetaRanking(Base, TimestampMixin, PublishMixin):
    __tablename__ = "meta_rankings"
    id: Mapped[uuid.UUID] = uuid_pk()
    weapon_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("weapons.id", ondelete="CASCADE"), nullable=False)
    tier: Mapped[str] = mapped_column(String(2), nullable=False)  # S,A,B,C,D
    rank_position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    meta_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    popularity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    recommended_loadout_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("loadouts.id", ondelete="SET NULL"), nullable=True)
    source: Mapped[str] = mapped_column(String(120), default="manual")  # manual/automated
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="")

    weapon = relationship("Weapon", back_populates="meta_entries")
    recommended_loadout = relationship("Loadout")
    __table_args__ = (Index("ix_meta_current_tier", "is_current", "tier"),)


class MetaHistory(Base, TimestampMixin):
    __tablename__ = "meta_history"
    id: Mapped[uuid.UUID] = uuid_pk()
    weapon_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("weapons.id", ondelete="CASCADE"), nullable=False)
    tier: Mapped[str] = mapped_column(String(2), nullable=False)
    rank_position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    meta_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    popularity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    source: Mapped[str] = mapped_column(String(120), default="manual")
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    recorded_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


# -------------------- Players / Teams / Settings --------------------

class Team(Base, TimestampMixin):
    __tablename__ = "teams"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(170), unique=True, nullable=False)
    logo_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    region: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    website_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)


class Player(Base, TimestampMixin, SoftDeleteMixin, PublishMixin):
    __tablename__ = "players"
    id: Mapped[uuid.UUID] = uuid_pk()
    display_name: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(170), unique=True, index=True, nullable=False)
    username: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    team_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    country: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    platform: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)  # PC/Console
    input_device: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # controller/mkb
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    social_links: Mapped[dict] = mapped_column(JSON, default=dict)
    bio: Mapped[str] = mapped_column(Text, default="")

    team = relationship("Team")
    settings = relationship("PlayerSetting", back_populates="player", cascade="all, delete-orphan")


class PlayerSetting(Base, TimestampMixin):
    __tablename__ = "player_settings"
    id: Mapped[uuid.UUID] = uuid_pk()
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), nullable=False)
    setting_type: Mapped[str] = mapped_column(String(30), nullable=False)  # controller/mkb
    # Controller
    horizontal_sensitivity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    vertical_sensitivity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ads_sensitivity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    aim_response_curve: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    deadzone: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    button_layout: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    # MK&B
    mouse_dpi: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    mouse_sensitivity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ads_multiplier: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    polling_rate: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    keybinds: Mapped[dict] = mapped_column(JSON, default=dict)
    # Common
    fov: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    graphics: Mapped[dict] = mapped_column(JSON, default=dict)
    audio: Mapped[dict] = mapped_column(JSON, default=dict)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    player = relationship("Player", back_populates="settings")
