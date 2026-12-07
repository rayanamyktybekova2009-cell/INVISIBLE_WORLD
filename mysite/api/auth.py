"""Moderator authentication dependency and verification endpoint."""
import secrets
from fastapi import APIRouter, Depends, Header, HTTPException

from config import settings

router = APIRouter(prefix="/api/moderation", tags=["auth"])


def verify_moderator(x_moderator_password: str = Header(default="")) -> None:
    if not x_moderator_password or not secrets.compare_digest(
        x_moderator_password, settings.MODERATOR_PASSWORD
    ):
        raise HTTPException(status_code=401, detail="Invalid moderator password.")


@router.post("/verify")
def check_moderator_access(_: None = Depends(verify_moderator)):
    return {"authenticated": True}
