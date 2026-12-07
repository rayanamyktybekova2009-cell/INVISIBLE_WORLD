"""LangChain + Gemini AI Assistant endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from config import settings
from mysite.chain.assistant import ask_accessibility_assistant
from mysite.database.db import get_db
from mysite.database.schema import AssistantRequestIn, AssistantResponseOut

router = APIRouter(prefix="/api/assistant", tags=["ai"])


@router.get("/status")
def assistant_status():
    return {
        "gemini_configured": bool(settings.GEMINI_API_KEY),
        "model": settings.GEMINI_MODEL if settings.GEMINI_API_KEY else "kyrgyzstan-solution-center-db",
        "supported_languages": ["ky", "ru", "en"],
    }


@router.post("/ask", response_model=AssistantResponseOut)
def ask_assistant(payload: AssistantRequestIn, db: Session = Depends(get_db)):
    return ask_accessibility_assistant(db, payload)
