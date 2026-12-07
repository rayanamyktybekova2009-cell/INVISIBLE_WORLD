"""Accessibility problem reporting, incorrect-info flagging, and pre-publication moderation."""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from config import VALID_BARRIER_IDS, VALID_CATEGORY_IDS, VALID_FLAG_REASONS, settings
from mysite.api.auth import verify_moderator
from mysite.database.db import get_db
from mysite.database.models import AccessibilityReport, CorrectionFlag, Region
from mysite.database.schema import (
    FlagCreateIn,
    FlagOut,
    FlagResolutionIn,
    ModerationDecisionIn,
    ReportCreateResponse,
    ReportPublicOut,
)
from mysite.services.analysis import (
    delete_uploaded_image,
    sanitize_text,
    save_verified_image,
    serialize_report,
)

router = APIRouter(prefix="/api", tags=["reports"])


@router.get("/reports", response_model=list[ReportPublicOut])
def list_public_reports(
    country_code: str = Query(default=settings.DEFAULT_COUNTRY),
    region_id: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    barrier_type: Optional[str] = Query(default=None),
    verification_status: Optional[str] = Query(default=None),
    report_status: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(AccessibilityReport).filter(
        AccessibilityReport.country_code == country_code.upper(),
        AccessibilityReport.moderation_status == "published",
    )
    if region_id:
        query = query.filter(AccessibilityReport.region_id == region_id)
    if category:
        query = query.filter(AccessibilityReport.category == category)
    if barrier_type:
        query = query.filter(AccessibilityReport.barrier_type == barrier_type)
    if verification_status:
        query = query.filter(AccessibilityReport.verification_status == verification_status)
    if report_status:
        query = query.filter(AccessibilityReport.report_status == report_status)

    reports = query.order_by(AccessibilityReport.created_at.desc()).all()
    if not reports:
        return []

    report_ids = [r.id for r in reports]
    flag_counts = dict(
        db.query(CorrectionFlag.report_id, func.count(CorrectionFlag.id))
        .filter(CorrectionFlag.report_id.in_(report_ids), CorrectionFlag.status == "open")
        .group_by(CorrectionFlag.report_id)
        .all()
    )
    return [serialize_report(r, open_flags_count=flag_counts.get(r.id, 0)) for r in reports]


@router.post("/reports", response_model=ReportCreateResponse, status_code=201)
async def create_report(
    region_id: str = Form(...),
    place_name: str = Form(..., min_length=2, max_length=160),
    address_hint: str = Form(default="", max_length=220),
    latitude: float = Form(...),
    longitude: float = Form(...),
    category: str = Form(...),
    barrier_type: str = Form(...),
    description: str = Form(..., min_length=8, max_length=2000),
    language: str = Form(default="ky"),
    no_personal_info_confirmed: bool = Form(...),
    photo_permission: bool = Form(default=False),
    image: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
):
    if not no_personal_info_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Please confirm that the report does not include personal information.",
        )

    region = db.get(Region, region_id)
    if not region:
        raise HTTPException(status_code=400, detail="Selected region is not supported.")
    if category not in VALID_CATEGORY_IDS:
        raise HTTPException(status_code=400, detail="Invalid accessibility category.")
    if barrier_type not in VALID_BARRIER_IDS:
        raise HTTPException(status_code=400, detail="Invalid barrier type.")
    if region.country_code == "KG" and not (39.0 <= latitude <= 43.5 and 69.0 <= longitude <= 80.5):
        raise HTTPException(status_code=400, detail="Coordinates must lie within the Kyrgyz Republic.")

    clean_place, pii_place = sanitize_text(place_name)
    clean_addr, pii_addr = sanitize_text(address_hint)
    clean_desc, pii_desc = sanitize_text(description)
    pii_redacted = pii_place or pii_addr or pii_desc

    saved_filename: str | None = None
    if image is not None and bool(image.filename):
        saved_filename = await save_verified_image(image, photo_permission=photo_permission)

    lang = language if language in {"ky", "ru", "en"} else "ky"
    next_num = (db.query(func.max(AccessibilityReport.id)).scalar() or 0) + 1
    ref_code = f"{region.country_code}-{next_num:04d}"

    report = AccessibilityReport(
        reference_code=ref_code,
        country_code=region.country_code,
        region_id=region.id,
        place_name=clean_place,
        address_hint=clean_addr,
        latitude=round(latitude, 6),
        longitude=round(longitude, 6),
        category=category,
        barrier_type=barrier_type,
        description=clean_desc,
        language=lang,
        image_filename=saved_filename,
        photo_permission=bool(photo_permission and saved_filename is not None),
        photo_approved=False,
        moderation_status="pending_review",
        verification_status="unverified",
        report_status="open",
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return ReportCreateResponse(
        id=report.id,
        reference_code=report.reference_code,
        moderation_status=report.moderation_status,
        verification_status=report.verification_status,
        pii_redacted=pii_redacted,
        message_ky=(
            f"Билдирүүңүз ({report.reference_code}) кабыл алынды жана жарыяланардан мурун "
            "модерациядан өтөт. Жеке маалыматтар жарыяланбайт."
        ),
        message_ru=(
            f"Ваше сообщение ({report.reference_code}) принято и направлено на проверку перед публикацией. "
            "Личные данные не публикуются."
        ),
        message_en=(
            f"Your report ({report.reference_code}) was submitted for review before public display. "
            "Personal information is never published."
        ),
    )


@router.get("/reports/track/{reference_code}")
def track_report_status(reference_code: str, db: Session = Depends(get_db)):
    report = (
        db.query(AccessibilityReport)
        .filter(AccessibilityReport.reference_code == reference_code.strip().upper())
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="Report code not found.")
    return {
        "reference_code": report.reference_code,
        "region_id": report.region_id,
        "category": report.category,
        "moderation_status": report.moderation_status,
        "verification_status": report.verification_status,
        "report_status": report.report_status,
        "created_at": report.created_at,
        "reviewed_at": report.reviewed_at,
    }


@router.post("/reports/{report_id}/flags", status_code=201)
def report_incorrect_information(
    report_id: int,
    payload: FlagCreateIn,
    db: Session = Depends(get_db),
):
    report = db.get(AccessibilityReport, report_id)
    if not report or report.moderation_status != "published":
        raise HTTPException(status_code=404, detail="Published report not found.")
    if payload.reason not in VALID_FLAG_REASONS:
        raise HTTPException(status_code=400, detail="Invalid correction reason.")

    clean_details, _ = sanitize_text(payload.details)
    flag = CorrectionFlag(
        report_id=report.id,
        reason=payload.reason,
        details=clean_details,
        status="open",
    )
    db.add(flag)
    db.commit()
    db.refresh(flag)
    return {
        "id": flag.id,
        "report_id": report.id,
        "reference_code": report.reference_code,
        "status": flag.status,
    }


@router.get("/moderation/reports", response_model=list[ReportPublicOut])
def list_all_reports_for_moderation(
    moderation_status: Optional[str] = Query(default=None),
    _: None = Depends(verify_moderator),
    db: Session = Depends(get_db),
):
    query = db.query(AccessibilityReport)
    if moderation_status:
        query = query.filter(AccessibilityReport.moderation_status == moderation_status)
    reports = query.order_by(AccessibilityReport.created_at.desc()).all()
    if not reports:
        return []

    ids = [r.id for r in reports]
    flag_counts = dict(
        db.query(CorrectionFlag.report_id, func.count(CorrectionFlag.id))
        .filter(CorrectionFlag.report_id.in_(ids), CorrectionFlag.status == "open")
        .group_by(CorrectionFlag.report_id)
        .all()
    )
    return [
        serialize_report(r, open_flags_count=flag_counts.get(r.id, 0), include_unapproved_photo=True)
        for r in reports
    ]


@router.patch("/moderation/reports/{report_id}", response_model=ReportPublicOut)
def review_report(
    report_id: int,
    decision: ModerationDecisionIn,
    _: None = Depends(verify_moderator),
    db: Session = Depends(get_db),
):
    report = db.get(AccessibilityReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    report.moderation_status = decision.moderation_status
    report.verification_status = decision.verification_status
    report.report_status = decision.report_status
    clean_note, _ = sanitize_text(decision.moderator_note)
    report.moderator_note = clean_note
    report.reviewed_at = datetime.now(timezone.utc)

    if decision.strip_photo and report.image_filename:
        delete_uploaded_image(report.image_filename)
        report.image_filename = None
        report.photo_approved = False
        report.photo_permission = False
    elif decision.photo_approved is not None:
        report.photo_approved = bool(decision.photo_approved and report.photo_permission)

    db.commit()
    db.refresh(report)

    open_flags = (
        db.query(func.count(CorrectionFlag.id))
        .filter(CorrectionFlag.report_id == report.id, CorrectionFlag.status == "open")
        .scalar()
        or 0
    )
    return serialize_report(report, open_flags_count=open_flags, include_unapproved_photo=True)


@router.get("/moderation/flags", response_model=list[FlagOut])
def list_correction_flags(
    status: Optional[str] = Query(default="open"),
    _: None = Depends(verify_moderator),
    db: Session = Depends(get_db),
):
    query = db.query(CorrectionFlag).join(AccessibilityReport)
    if status:
        query = query.filter(CorrectionFlag.status == status)
    flags = query.order_by(CorrectionFlag.created_at.desc()).all()
    return [
        FlagOut(
            id=f.id,
            report_id=f.report_id,
            report_reference_code=f.report.reference_code,
            report_place_name=f.report.place_name,
            reason=f.reason,
            details=f.details,
            status=f.status,
            created_at=f.created_at,
        )
        for f in flags
    ]


@router.patch("/moderation/flags/{flag_id}")
def resolve_correction_flag(
    flag_id: int,
    payload: FlagResolutionIn,
    _: None = Depends(verify_moderator),
    db: Session = Depends(get_db),
):
    flag = db.get(CorrectionFlag, flag_id)
    if not flag:
        raise HTTPException(status_code=404, detail="Correction flag not found.")
    flag.status = payload.status
    db.commit()
    return {"id": flag.id, "status": flag.status}
