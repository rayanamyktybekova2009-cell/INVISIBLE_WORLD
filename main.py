"""Main FastAPI application for Invisible World — Kyrgyzstan Edition."""
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from config import settings
from mysite.admin.setup import setup_admin
from mysite.api import ai, auth, dashboard, map as map_api, reports, solutions
from mysite.database.db import get_db
from mysite.database.models import AccessibilityReport
from setup import init_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_database()
    yield


invisible_world_app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Invisible World — Kyrgyzstan Edition: Accessibility Map, Solution Center & LangChain + Gemini AI Assistant.",
    lifespan=lifespan,
)
app = invisible_world_app

app.mount("/static", StaticFiles(directory=str(settings.STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(settings.TEMPLATES_DIR))

app.include_router(map_api.router)
app.include_router(auth.router)
app.include_router(reports.router)
app.include_router(solutions.router)
app.include_router(dashboard.router)
app.include_router(ai.router)

setup_admin(app)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "country": settings.DEFAULT_COUNTRY,
        "default_language": settings.DEFAULT_LANGUAGE,
    }


@app.get("/api/media/{filename}")
def serve_approved_media(
    filename: str,
    x_moderator_password: str = Header(default=""),
    db: Session = Depends(get_db),
):
    safe_name = Path(filename).name
    if safe_name != filename:
        raise HTTPException(status_code=400, detail="Invalid filename.")

    report = (
        db.query(AccessibilityReport)
        .filter(AccessibilityReport.image_filename == safe_name)
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="Image not found.")

    is_moderator = bool(
        x_moderator_password
        and secrets.compare_digest(x_moderator_password, settings.MODERATOR_PASSWORD)
    )
    is_publicly_approved = (
        report.moderation_status == "published"
        and report.photo_permission
        and report.photo_approved
    )

    if not (is_publicly_approved or is_moderator):
        raise HTTPException(status_code=403, detail="Photo is awaiting moderation or not approved.")

    file_path = settings.UPLOAD_DIR / safe_name
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Image file missing.")
    return FileResponse(file_path)


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"app_name": settings.APP_NAME},
    )


if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=True)
