import httpx
from pydantic import ValidationError

from errors.auth_unavailable import AuthUnavailable
from schemas.user import CurrentUser

# nomes do cookie de sessão que a API de autenticação usa (só eles são repassados); ajuste para a sua API
SESSION_COOKIES = ("__Host-sid", "sid")
TIMEOUT_SECONDS = 3.0


def _session_cookie(cookie_header):
    if not cookie_header:
        return None
    for part in cookie_header.split(";"):
        name, _, value = part.strip().partition("=")
        if name in SESSION_COOKIES and value:
            return f"{name}={value}"
    return None


class AuthAPIProvider:
    def __init__(self, base_url, client=None):
        self.base_url = base_url.rstrip("/")
        self.client = client or httpx.AsyncClient(timeout=TIMEOUT_SECONDS)

    async def me(self, cookie_header, authorization, forwarded_for=None):
        """O usuário que a API de autenticação reconhece, ou None. Falha de rede ou resposta inesperada: AuthUnavailable."""
        headers = {}
        session_cookie = _session_cookie(cookie_header)
        if session_cookie:
            headers["cookie"] = session_cookie
        if authorization:
            headers["authorization"] = authorization
        if not headers:
            return None
        if forwarded_for:
            headers["x-forwarded-for"] = forwarded_for

        try:
            response = await self.client.get(f"{self.base_url}/me", headers=headers)
        except httpx.HTTPError:
            raise AuthUnavailable()

        if response.status_code in (401, 403):
            return None
        if response.status_code != 200:
            raise AuthUnavailable()
        try:
            return CurrentUser.model_validate(response.json())
        except (ValueError, ValidationError):
            raise AuthUnavailable()

    async def close(self):
        await self.client.aclose()
