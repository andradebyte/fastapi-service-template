import logging

log = logging.getLogger("template.mailer")


class MailerProvider:
    """Provider de e-mail de exemplo: só registra no log. Troque pelo seu (SMTP, SES, SendGrid...),
    mantendo a mesma interface, que o serviço não precisa mudar."""

    async def send_welcome(self, email, name):
        log.info("e-mail de boas-vindas para o usuário %s", name)
