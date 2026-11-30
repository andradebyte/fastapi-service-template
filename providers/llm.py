import logging

from openai import APIError, AsyncOpenAI

from errors.llm_unavailable import LLMUnavailable

log = logging.getLogger("template.llm")

TIMEOUT_SECONDS = 30.0


class LLMProvider:
    """Chamada ao modelo de linguagem (OpenAI, Responses API). Só fala com a API: sem regra de negócio.

    Qualquer falha (sem chave, rede, limite, erro da API) vira `LLMUnavailable`, sem repassar o texto
    do erro, que pode trazer pedaços da chave.
    """

    def __init__(self, api_key, model, client=None):
        self.model = model
        self.api_key = api_key
        self.client = client or AsyncOpenAI(api_key=api_key or "nao-configurada", timeout=TIMEOUT_SECONDS, max_retries=2)

    async def complete(self, prompt, instructions=None):
        """Devolve o texto da resposta do modelo para o `prompt` (e as `instructions` de sistema, se houver)."""
        if not self.api_key:
            raise LLMUnavailable()
        try:
            response = await self.client.responses.create(model=self.model, instructions=instructions, input=prompt)
        except APIError as error:
            log.warning("falha na chamada ao LLM: %s (status %s)", type(error).__name__, getattr(error, "status_code", None))
            raise LLMUnavailable()
        return response.output_text

    async def close(self):
        await self.client.close()
