from configs.config import Settings
from providers.llm import LLMProvider

MAX_PROMPT_CHARS = 8000


class LLMService:
    """Regras da chamada ao modelo: valida a entrada e define as instruções; o provider faz a chamada."""

    INSTRUCTIONS = "Responda em português do Brasil, de forma curta e objetiva."

    def __init__(self, provider: LLMProvider | None = None):
        if provider is None:
            settings = Settings()
            provider = LLMProvider(settings.OPENAI_API_KEY, settings.OPENAI_MODEL)
        self.provider = provider

    async def ask(self, prompt):
        prompt = (prompt or "").strip()
        if not prompt:
            raise ValueError("A pergunta não pode ser vazia")
        if len(prompt) > MAX_PROMPT_CHARS:
            raise ValueError(f"A pergunta passa de {MAX_PROMPT_CHARS} caracteres")
        return await self.provider.complete(prompt, self.INSTRUCTIONS)
