from types import SimpleNamespace

from schemas.user import CurrentUser

ADMIN = {"id": "1", "email": "ana@example.com", "name": "Ana", "role": "admin"}
OPERATOR = {"id": "2", "email": "ope@example.com", "name": "Ope", "role": "operator"}
COOKIE = {"cookie": "__Host-sid=valido"}
NOW = "2026-11-30T12:00:00Z"


class FakeProvider:
    """Faz o papel da API de autenticação: devolve o usuário combinado (ou falha) sem rede."""

    def __init__(self, user=None, error=None):
        self.user, self.error, self.calls = user, error, []

    async def me(self, cookie, authorization, forwarded_for=None):
        self.calls.append((cookie, authorization, forwarded_for))
        if not cookie and not authorization:
            return None
        if self.error:
            raise self.error
        return CurrentUser(**self.user) if self.user else None


class FakeUserService:
    async def list(self):
        return [SimpleNamespace(id=1, name="Maria", email="maria@example.com", active=True, created_at=NOW)]

    async def get(self, user_id):
        return SimpleNamespace(id=user_id, name="Maria", email="maria@example.com", active=True, created_at=NOW)

    async def create(self, name, email):
        return SimpleNamespace(id=2, name=name, email=email, active=True, created_at=NOW)
