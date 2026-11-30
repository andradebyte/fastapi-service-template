from errors.forbidden import Forbidden
from errors.unauthorized import Unauthorized
from providers.auth_api import AuthAPIProvider


class AuthService:
    def __init__(self, provider: AuthAPIProvider):
        self.provider = provider

    async def authenticate(self, cookie_header, authorization, forwarded_for=None):
        user = await self.provider.me(cookie_header, authorization, forwarded_for)
        if user is None:
            raise Unauthorized()
        return user

    @staticmethod
    def ensure_role(user, roles):
        if user.role not in roles:
            raise Forbidden()
        return user
