import asyncio
from types import SimpleNamespace

import pytest

from errors.conflict import Conflict
from errors.not_found import NotFound
from services.users import UserService


class FakeRepository:
    def __init__(self):
        self.rows = {}

    async def list(self):
        return list(self.rows.values())

    async def get(self, user_id):
        return self.rows.get(user_id)

    async def get_by_email(self, email):
        return next((row for row in self.rows.values() if row.email == email), None)

    async def add(self, name, email):
        row = SimpleNamespace(id=len(self.rows) + 1, name=name, email=email)
        self.rows[row.id] = row
        return row


class FakeMailer:
    def __init__(self, error=None):
        self.sent, self.error = [], error

    async def send_welcome(self, email, name):
        if self.error:
            raise self.error
        self.sent.append((email, name))


def run(coro):
    return asyncio.run(coro)


def service(mailer=None, repository=None):
    return UserService(repository or FakeRepository(), mailer or FakeMailer())


def test_cria_normaliza_e_avisa_pelo_provider():
    mailer = FakeMailer()
    repository = FakeRepository()
    user = run(service(mailer, repository).create("  Maria  ", "  MARIA@Example.com "))
    assert (user.name, user.email) == ("Maria", "maria@example.com")
    assert repository.rows[1] is user
    assert mailer.sent == [("maria@example.com", "Maria")]


@pytest.mark.parametrize("name,email", [("", "a@b.com"), ("   ", "a@b.com"), (None, "a@b.com"), ("Ana", ""), ("Ana", "sem-arroba"), ("Ana", "@b.com"), ("Ana", "a@")])
def test_entrada_invalida_e_recusada_sem_tocar_no_banco_nem_no_provider(name, email):
    mailer, repository = FakeMailer(), FakeRepository()
    with pytest.raises(ValueError):
        run(service(mailer, repository).create(name, email))
    assert repository.rows == {} and mailer.sent == []


def test_email_repetido_vira_conflito():
    svc = service()
    run(svc.create("Ana", "ana@example.com"))
    with pytest.raises(Conflict):
        run(svc.create("Outra Ana", "ANA@example.com"))


def test_falha_no_provider_nao_desfaz_o_cadastro():
    repository = FakeRepository()
    user = run(service(FakeMailer(error=RuntimeError("smtp fora")), repository).create("Ana", "ana@example.com"))
    assert repository.rows[user.id] is user


def test_usuario_inexistente_vira_not_found():
    with pytest.raises(NotFound):
        run(service().get(99))
