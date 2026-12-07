"""Mount SQLAdmin at /admin with moderator password authentication."""
import secrets
from fastapi import FastAPI
from sqladmin import Admin
from sqladmin.authentication import AuthenticationBackend
from starlette.requests import Request

from config import settings
from mysite.admin.views import (
    AccessibilityReportAdmin,
    CorrectionFlagAdmin,
    CountryAdmin,
    RegionAdmin,
    SolutionAdmin,
)
from mysite.database.db import engine


class ModeratorAdminAuth(AuthenticationBackend):
    async def login(self, request: Request) -> bool:
        form = await request.form()
        password = str(form.get("password", ""))
        if secrets.compare_digest(password, settings.MODERATOR_PASSWORD):
            request.session.update({"iw_admin_authenticated": True})
            return True
        return False

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        return bool(request.session.get("iw_admin_authenticated"))


def setup_admin(app: FastAPI) -> Admin:
    auth_backend = ModeratorAdminAuth(secret_key=settings.SECRET_KEY)
    admin = Admin(
        app=app,
        engine=engine,
        title="Invisible World KG — Admin",
        authentication_backend=auth_backend,
    )
    admin.add_view(AccessibilityReportAdmin)
    admin.add_view(CorrectionFlagAdmin)
    admin.add_view(SolutionAdmin)
    admin.add_view(RegionAdmin)
    admin.add_view(CountryAdmin)
    return admin
