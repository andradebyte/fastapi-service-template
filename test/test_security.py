import asyncio

import httpx
import pytest

from errors.auth_unavailable import AuthUnavailable
from providers.auth_api import AuthAPIProvider
from schemas.user import CurrentUser
from support import ADMIN, COOKIE, OPERATOR, FakeProvider


def run(coro):
    return asyncio.run(coro)


def provider_with(handler):
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return AuthAPIProvider("http://auth-api:3000/", client)


class TestProvider:
    def test_encaminha_so_o_cookie_de_sessao_e_o_ip_do_cliente(self):
        seen = {}

        def handler(request):
            seen.update(request.headers)
            seen["url"] = str(request.url)
            return httpx.Response(200, json=ADMIN)

        user = run(provider_with(handler).me("analytics=abc; __Host-sid=SEGREDO; tema=escuro", None, "203.0.113.9"))

        assert user == CurrentUser(**ADMIN)
        assert seen["url"] == "http://auth-api:3000/me"
        assert seen["cookie"] == "__Host-sid=SEGREDO"
        assert seen["x-forwarded-for"] == "203.0.113.9"

    def test_encaminha_o_bearer(self):
        seen = {}

        def handler(request):
            seen.update(request.headers)
            return httpx.Response(200, json=OPERATOR)

        run(provider_with(handler).me(None, "Bearer abc", None))
        assert seen["authorization"] == "Bearer abc"

    def test_sem_credencial_nem_chama_a_api(self):
        def handler(request):
            raise AssertionError("não deveria chamar a API")

        assert run(provider_with(handler).me(None, None)) is None
        assert run(provider_with(handler).me("outro=1", None)) is None

    @pytest.mark.parametrize("status", [401, 403])
    def test_nao_autenticado(self, status):
        assert run(provider_with(lambda request: httpx.Response(status)).me("__Host-sid=x", None)) is None

    @pytest.mark.parametrize("status", [429, 500, 502, 204])
    def test_resposta_inesperada_bloqueia(self, status):
        with pytest.raises(AuthUnavailable):
            run(provider_with(lambda request: httpx.Response(status)).me("__Host-sid=x", None))

    def test_rede_fora_bloqueia(self):
        def handler(request):
            raise httpx.ConnectError("fora")

        with pytest.raises(AuthUnavailable):
            run(provider_with(handler).me("__Host-sid=x", None))

    @pytest.mark.parametrize("body", [{"id": "1"}, {**ADMIN, "role": "root"}, "texto"])
    def test_corpo_invalido_bloqueia(self, body):
        with pytest.raises(AuthUnavailable):
            run(provider_with(lambda request: httpx.Response(200, json=body)).me("__Host-sid=x", None))


class TestAdminProtegido:
    def test_sem_credencial_401(self, build_client):
        assert build_client(FakeProvider(user=ADMIN)).get("/admin/users").status_code == 401

    def test_credencial_invalida_401(self, build_client):
        assert build_client(FakeProvider(user=None)).get("/admin/users", headers=COOKIE).status_code == 401

    def test_operador_le_mas_nao_escreve(self, build_client):
        client = build_client(FakeProvider(user=OPERATOR))
        assert client.get("/admin/users", headers=COOKIE).status_code == 200
        assert client.get("/admin/users/1", headers=COOKIE).status_code == 200
        assert client.post("/admin/users", json={"name": "x", "email": "x@example.com"}, headers=COOKIE).status_code == 403

    def test_admin_escreve(self, build_client):
        client = build_client(FakeProvider(user=ADMIN))
        response = client.post("/admin/users", json={"name": "Novo", "email": "novo@example.com"}, headers=COOKIE)
        assert response.status_code == 201
        assert response.json()["email"] == "novo@example.com"

    def test_auth_api_fora_bloqueia_com_503(self, build_client):
        response = build_client(FakeProvider(error=AuthUnavailable())).get("/admin/users", headers=COOKIE)
        assert response.status_code == 503
        assert "valido" not in response.text

    def test_repassa_credencial_e_ip_para_a_auth_api(self, build_client):
        provider = FakeProvider(user=ADMIN)
        build_client(provider).get("/admin/users", headers={**COOKIE, "authorization": "Bearer t", "x-forwarded-for": "198.51.100.7"})
        assert provider.calls == [("__Host-sid=valido", "Bearer t", "198.51.100.7")]


class TestCsrf:
    def post(self, client, **headers):
        return client.post("/admin/users", json={"name": "x", "email": "x@example.com"}, headers={**COOKIE, **headers})

    def test_outro_site_e_barrado(self, build_client):
        client = build_client(FakeProvider(user=ADMIN))
        assert self.post(client, **{"sec-fetch-site": "cross-site"}).status_code == 403
        assert self.post(client, **{"sec-fetch-site": "same-site"}).status_code == 403
        assert self.post(client, origin="https://evil.example").status_code == 403
        assert self.post(client, origin="null").status_code == 403

    def test_mesma_origem_e_clientes_sem_navegador_passam(self, build_client):
        client = build_client(FakeProvider(user=ADMIN))
        assert self.post(client, **{"sec-fetch-site": "same-origin"}).status_code == 201
        assert self.post(client, origin="http://painel.local").status_code == 201
        assert self.post(client).status_code == 201

    def test_leitura_de_outro_site_nao_e_barrada_pelo_csrf(self, build_client):
        client = build_client(FakeProvider(user=ADMIN))
        response = client.get("/admin/users", headers={**COOKIE, "sec-fetch-site": "cross-site"})
        assert response.status_code == 200


class TestUsuariosNasRotas:
    def test_valida_e_devolve_o_usuario_criado(self, build_client):
        client = build_client(FakeProvider(user=ADMIN))
        response = client.post("/admin/users", json={"name": "Ana", "email": "ana@example.com"}, headers=COOKIE)
        assert response.status_code == 201
        assert response.json()["email"] == "ana@example.com"
        assert client.post("/admin/users", json={"name": "Ana"}, headers=COOKIE).status_code == 422
