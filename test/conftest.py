import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from errors.handlers import register_error_handlers
from routes import admin, users
from routes.security import get_auth_service
from services.auth import AuthService
from support import FakeUserService


@pytest.fixture
def build_client():
    """Monta um app só com /admin; a API de autenticação e o serviço de usuários são de mentira."""

    def factory(provider):
        app = FastAPI()
        register_error_handlers(app)
        app.include_router(admin.router)
        app.dependency_overrides[get_auth_service] = lambda: AuthService(provider)
        app.dependency_overrides[users.get_user_service] = FakeUserService
        return TestClient(app, base_url="http://painel.local")

    return factory
