from functools import lru_cache
from urllib.parse import urlsplit

from fastapi import Depends, Request

from configs.config import Settings
from errors.forbidden import Forbidden
from providers.auth_api import AuthAPIProvider
from services.auth import AuthService

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@lru_cache
def get_auth_service():
    return AuthService(AuthAPIProvider(Settings().AUTH_API_URL))


async def current_user(request: Request, service: AuthService = Depends(get_auth_service)):
    return await service.authenticate(
        request.headers.get("cookie"),
        request.headers.get("authorization"),
        request.headers.get("x-forwarded-for"),
    )


def require_role(*roles):
    async def dependency(user=Depends(current_user)):
        return AuthService.ensure_role(user, roles)

    return dependency


def csrf_guard(request: Request):
    """Barra escrita vinda de outro site: o cookie de sessão é enviado pelo navegador a qualquer origem."""
    if request.method not in UNSAFE_METHODS:
        return
    site = request.headers.get("sec-fetch-site")
    if site:
        if site in ("same-origin", "none"):
            return
        raise Forbidden()
    origin = request.headers.get("origin")
    if origin is None:
        return
    if urlsplit(origin).netloc != request.headers.get("host"):
        raise Forbidden()
