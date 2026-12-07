"""Privacy PII redaction, safe image EXIF stripping, and live SQLite analytics."""
import io
import re
import uuid
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from sqlalchemy import func
from sqlalchemy.orm import Session

from config import BARRIER_TYPES, CATEGORIES, settings
from mysite.database.models import AccessibilityReport, CorrectionFlag, Region, Solution
from mysite.database.schema import ReportPublicOut

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
KG_PHONE_RE = re.compile(
    r"(?:\+?996[\s\-()]*)?(?:0[\s\-()]*)?(?:5\d{2}|7\d{2}|2\d{2}|9\d{2}|312|3222)[\s\-()]*\d{3}[\s\-()]*\d{3}\b"
)
GENERIC_PHONE_RE = re.compile(r"\+\d{1,3}[\s\-()]*(?:\d[\s\-()]*){7,12}\d")
ID_NUMBER_RE = re.compile(r"\b(?:ID|AN)\s*\d{7}\b|\b\d{14}\b", re.IGNORECASE)

ALLOWED_IMAGE_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}


def sanitize_text(text: str) -> Tuple[str, bool]:
    """Strip accidental personal contact details or IDs before public storage."""
    if not text:
        return "", False
    cleaned = text.strip()
    redacted = False
    for pattern, token in (
        (EMAIL_RE, "[email redacted]"),
        (KG_PHONE_RE, "[phone redacted]"),
        (GENERIC_PHONE_RE, "[phone redacted]"),
        (ID_NUMBER_RE, "[id redacted]"),
    ):
        updated = pattern.sub(token, cleaned)
        if updated != cleaned:
            redacted = True
            cleaned = updated
    return cleaned, redacted


async def save_verified_image(upload: UploadFile, photo_permission: bool) -> str:
    """Require explicit consent, validate format/size, and strip EXIF/GPS metadata."""
    if not photo_permission:
        raise HTTPException(
            status_code=400,
            detail="Explicit permission is required before uploading a photograph.",
        )

    raw = await upload.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded image file is empty.")
    if len(raw) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="Image exceeds the 5 MB size limit.")

    try:
        with Image.open(io.BytesIO(raw)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ALLOWED_IMAGE_FORMATS:
                raise HTTPException(
                    status_code=400,
                    detail="Only JPEG, PNG, and WEBP photographs are supported.",
                )
            rgb_img = img.convert("RGB") if fmt == "JPEG" else img.convert("RGBA")
            rgb_img.thumbnail((1600, 1600))
            settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            ext = ALLOWED_IMAGE_FORMATS[fmt]
            filename = f"{uuid.uuid4().hex}{ext}"
            target: Path = settings.UPLOAD_DIR / filename
            save_kwargs = {"quality": 85} if fmt in {"JPEG", "WEBP"} else {}
            rgb_img.save(target, format=fmt, **save_kwargs)
            return filename
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=400, detail="Invalid or corrupted image file.")


def delete_uploaded_image(filename: str | None) -> None:
    if not filename:
        return
    safe_name = Path(filename).name
    target = settings.UPLOAD_DIR / safe_name
    if target.exists() and target.is_file():
        try:
            target.unlink()
        except OSError:
            pass


def serialize_report(
    report: AccessibilityReport,
    open_flags_count: int = 0,
    include_unapproved_photo: bool = False,
) -> ReportPublicOut:
    image_url = None
    if report.image_filename:
        if include_unapproved_photo or (
            report.moderation_status == "published"
            and report.photo_approved
            and report.photo_permission
        ):
            image_url = f"/api/media/{report.image_filename}"

    return ReportPublicOut(
        id=report.id,
        reference_code=report.reference_code,
        country_code=report.country_code,
        region_id=report.region_id,
        place_name=report.place_name,
        address_hint=report.address_hint,
        latitude=report.latitude,
        longitude=report.longitude,
        category=report.category,
        barrier_type=report.barrier_type,
        description=report.description,
        language=report.language,
        image_url=image_url,
        moderation_status=report.moderation_status,
        verification_status=report.verification_status,
        report_status=report.report_status,
        moderator_note=report.moderator_note or "",
        open_flags_count=open_flags_count,
        created_at=report.created_at,
        reviewed_at=report.reviewed_at,
    )


def compute_live_dashboard_stats(db: Session, country_code: str = "KG") -> dict:
    """Query 100% real statistics directly from database.db (never fabricated)."""
    code = country_code.upper()
    published_filter = (
        AccessibilityReport.country_code == code,
        AccessibilityReport.moderation_status == "published",
    )

    total_published = db.query(func.count(AccessibilityReport.id)).filter(*published_filter).scalar() or 0
    total_pending = (
        db.query(func.count(AccessibilityReport.id))
        .filter(
            AccessibilityReport.country_code == code,
            AccessibilityReport.moderation_status == "pending_review",
        )
        .scalar()
        or 0
    )
    verified_count = (
        db.query(func.count(AccessibilityReport.id))
        .filter(*published_filter, AccessibilityReport.verification_status == "verified")
        .scalar()
        or 0
    )
    unverified_count = (
        db.query(func.count(AccessibilityReport.id))
        .filter(*published_filter, AccessibilityReport.verification_status == "unverified")
        .scalar()
        or 0
    )
    resolved_count = (
        db.query(func.count(AccessibilityReport.id))
        .filter(*published_filter, AccessibilityReport.report_status == "resolved")
        .scalar()
        or 0
    )
    in_progress_count = (
        db.query(func.count(AccessibilityReport.id))
        .filter(*published_filter, AccessibilityReport.report_status == "in_progress")
        .scalar()
        or 0
    )
    open_count = (
        db.query(func.count(AccessibilityReport.id))
        .filter(*published_filter, AccessibilityReport.report_status == "open")
        .scalar()
        or 0
    )
    total_solutions = (
        db.query(func.count(Solution.id)).filter(Solution.country_code == code).scalar() or 0
    )
    open_flags = (
        db.query(func.count(CorrectionFlag.id))
        .join(AccessibilityReport, CorrectionFlag.report_id == AccessibilityReport.id)
        .filter(AccessibilityReport.country_code == code, CorrectionFlag.status == "open")
        .scalar()
        or 0
    )

    regions = (
        db.query(Region)
        .filter(Region.country_code == code)
        .order_by(Region.sort_order.asc())
        .all()
    )
    region_counts = dict(
        db.query(AccessibilityReport.region_id, func.count(AccessibilityReport.id))
        .filter(*published_filter)
        .group_by(AccessibilityReport.region_id)
        .all()
    )
    region_verified = dict(
        db.query(AccessibilityReport.region_id, func.count(AccessibilityReport.id))
        .filter(*published_filter, AccessibilityReport.verification_status == "verified")
        .group_by(AccessibilityReport.region_id)
        .all()
    )

    by_region = [
        {
            "id": r.id,
            "ky": r.name_ky,
            "ru": r.name_ru,
            "en": r.name_en,
            "total": region_counts.get(r.id, 0),
            "verified": region_verified.get(r.id, 0),
        }
        for r in regions
    ]

    cat_counts = dict(
        db.query(AccessibilityReport.category, func.count(AccessibilityReport.id))
        .filter(*published_filter)
        .group_by(AccessibilityReport.category)
        .all()
    )
    by_category = [
        {
            "id": c["id"],
            "ky": c["ky"],
            "ru": c["ru"],
            "en": c["en"],
            "total": cat_counts.get(c["id"], 0),
        }
        for c in CATEGORIES
    ]

    barrier_counts = dict(
        db.query(AccessibilityReport.barrier_type, func.count(AccessibilityReport.id))
        .filter(*published_filter)
        .group_by(AccessibilityReport.barrier_type)
        .all()
    )
    by_barrier = [
        {
            "id": b["id"],
            "ky": b["ky"],
            "ru": b["ru"],
            "en": b["en"],
            "total": barrier_counts.get(b["id"], 0),
        }
        for b in BARRIER_TYPES
    ]

    return {
        "country_code": code,
        "summary": {
            "total_published": total_published,
            "pending_review": total_pending,
            "verified": verified_count,
            "unverified": unverified_count,
            "open": open_count,
            "in_progress": in_progress_count,
            "resolved": resolved_count,
            "solutions_count": total_solutions,
            "open_flags": open_flags,
        },
        "by_region": by_region,
        "by_category": by_category,
        "by_barrier": by_barrier,
    }
