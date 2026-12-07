"""Live Local Dashboard endpoint (strictly real database metrics)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from config import settings
from mysite.database.db import get_db
from mysite.services.analysis import compute_live_dashboard_stats

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("")
def get_dashboard_stats(
    country_code: str = Query(default=settings.DEFAULT_COUNTRY),
    db: Session = Depends(get_db),
):
    return compute_live_dashboard_stats(db, country_code=country_code)
