"""SQLAlchemy ORM models for Kyrgyzstan first and international expansion later."""
from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from mysite.database.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Country(Base):
    __tablename__ = "countries"

    code: Mapped[str] = mapped_column(String(8), primary_key=True)
    name_ky: Mapped[str] = mapped_column(String(120), nullable=False)
    name_ru: Mapped[str] = mapped_column(String(120), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    center_lat: Mapped[float] = mapped_column(Float, nullable=False)
    center_lng: Mapped[float] = mapped_column(Float, nullable=False)
    default_zoom: Mapped[int] = mapped_column(Integer, default=7)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    regions: Mapped[list["Region"]] = relationship(back_populates="country")

    def __str__(self) -> str:
        return f"{self.code} — {self.name_ky}"


class Region(Base):
    __tablename__ = "regions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    country_code: Mapped[str] = mapped_column(String(8), ForeignKey("countries.code"), index=True)
    name_ky: Mapped[str] = mapped_column(String(120), nullable=False)
    name_ru: Mapped[str] = mapped_column(String(120), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    center_lat: Mapped[float] = mapped_column(Float, nullable=False)
    center_lng: Mapped[float] = mapped_column(Float, nullable=False)
    zoom: Mapped[int] = mapped_column(Integer, default=11)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    country: Mapped["Country"] = relationship(back_populates="regions")
    reports: Mapped[list["AccessibilityReport"]] = relationship(back_populates="region")

    def __str__(self) -> str:
        return f"{self.name_ky} ({self.id})"


class AccessibilityReport(Base):
    __tablename__ = "accessibility_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reference_code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    country_code: Mapped[str] = mapped_column(
        String(8), ForeignKey("countries.code"), default="KG", index=True
    )
    region_id: Mapped[str] = mapped_column(String(64), ForeignKey("regions.id"), index=True)

    place_name: Mapped[str] = mapped_column(String(160), nullable=False)
    address_hint: Mapped[str] = mapped_column(String(220), default="")
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    category: Mapped[str] = mapped_column(String(32), index=True)
    barrier_type: Mapped[str] = mapped_column(String(48), index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(8), default="ky")

    image_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    photo_permission: Mapped[bool] = mapped_column(Boolean, default=False)
    photo_approved: Mapped[bool] = mapped_column(Boolean, default=False)

    moderation_status: Mapped[str] = mapped_column(
        String(32), default="pending_review", index=True
    )
    verification_status: Mapped[str] = mapped_column(
        String(32), default="unverified", index=True
    )
    report_status: Mapped[str] = mapped_column(
        String(32), default="open", index=True
    )

    moderator_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    region: Mapped["Region"] = relationship(back_populates="reports")
    flags: Mapped[list["CorrectionFlag"]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )

    def __str__(self) -> str:
        return f"{self.reference_code} — {self.place_name}"


class CorrectionFlag(Base):
    __tablename__ = "correction_flags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("accessibility_reports.id"), index=True
    )
    reason: Mapped[str] = mapped_column(String(48), nullable=False)
    details: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="open", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    report: Mapped["AccessibilityReport"] = relationship(back_populates="flags")

    def __str__(self) -> str:
        return f"Flag #{self.id} ({self.reason})"


class Solution(Base):
    __tablename__ = "solutions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    country_code: Mapped[str] = mapped_column(String(8), default="KG", index=True)
    category: Mapped[str] = mapped_column(String(32), index=True)
    venue_type: Mapped[str] = mapped_column(String(32), index=True)
    barrier_types: Mapped[str] = mapped_column(String(240), default="")
    effort_level: Mapped[str] = mapped_column(String(24), default="medium")

    title_ky: Mapped[str] = mapped_column(String(200), nullable=False)
    title_ru: Mapped[str] = mapped_column(String(200), nullable=False)
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)

    summary_ky: Mapped[str] = mapped_column(Text, nullable=False)
    summary_ru: Mapped[str] = mapped_column(Text, nullable=False)
    summary_en: Mapped[str] = mapped_column(Text, nullable=False)

    steps_ky: Mapped[str] = mapped_column(Text, nullable=False)
    steps_ru: Mapped[str] = mapped_column(Text, nullable=False)
    steps_en: Mapped[str] = mapped_column(Text, nullable=False)

    local_context_ky: Mapped[str] = mapped_column(Text, default="")
    local_context_ru: Mapped[str] = mapped_column(Text, default="")
    local_context_en: Mapped[str] = mapped_column(Text, default="")

    standards_ref: Mapped[str] = mapped_column(String(180), default="")

    def __str__(self) -> str:
        return f"{self.slug} — {self.title_ky}"
