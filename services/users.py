import logging

from database.repositories.users import UserRepository
from errors.conflict import Conflict
from errors.not_found import NotFound
from providers.mailer import MailerProvider
from utils.text import clean_text, looks_like_email, normalize_email

log = logging.getLogger("template.users")


class UserService:
    """Regras de usuário: valida, usa o repositório (banco) e chama o provider (e-mail)."""

    def __init__(self, users: UserRepository | None = None, mailer: MailerProvider | None = None):
        self.users = users or UserRepository()
        self.mailer = mailer or MailerProvider()

    async def list(self):
        return await self.users.list()

    async def get(self, user_id):
        user = await self.users.get(user_id)
        if user is None:
            raise NotFound(f"Usuário {user_id} não encontrado")
        return user

    async def create(self, name, email):
        name = clean_text(name)
        email = normalize_email(email)
        if not name:
            raise ValueError("O nome não pode ser vazio")
        if not looks_like_email(email):
            raise ValueError("E-mail inválido")
        if await self.users.get_by_email(email) is not None:
            raise Conflict("Já existe um usuário com este e-mail")

        user = await self.users.add(name, email)
        try:
            await self.mailer.send_welcome(user.email, user.name)
        except Exception:
            # o usuário já foi salvo; falha no e-mail não deve desfazer nem derrubar o cadastro
            log.exception("falha ao enviar o e-mail de boas-vindas (usuário %s)", user.id)
        return user
