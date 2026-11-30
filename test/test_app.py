from fastapi.testclient import TestClient

import main
from routes.security import get_auth_service
from services.auth import AuthService
from support import FakeProvider


def test_docs_desligados_e_health_publico():
    client = TestClient(main.app)
    assert client.get("/health").json() == {"status": "ok"}
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404


def test_admin_exige_login_no_app_real():
    main.app.dependency_overrides[get_auth_service] = lambda: AuthService(FakeProvider(user=None))
    try:
        assert TestClient(main.app).get("/admin/users").status_code == 401
    finally:
        main.app.dependency_overrides.clear()
