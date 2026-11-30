import asyncio
import json

import httpx
import pytest
from openai import AsyncOpenAI

from errors.llm_unavailable import LLMUnavailable
from providers.llm import LLMProvider
from services.llm import MAX_PROMPT_CHARS, LLMService

RESPONSE = {
    "id": "resp_1",
    "object": "response",
    "created_at": 0,
    "status": "completed",
    "model": "gpt-6-luna",
    "output": [
        {
            "type": "message",
            "id": "msg_1",
            "status": "completed",
            "role": "assistant",
            "content": [{"type": "output_text", "text": "Olá!", "annotations": []}],
        }
    ],
}


def run(coro):
    return asyncio.run(coro)


def provider_with(handler, api_key="sk-test-segredo"):
    client = AsyncOpenAI(
        api_key=api_key or "x",
        max_retries=0,
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
    )
    return LLMProvider(api_key, "gpt-6-luna", client)


class TestProvider:
    def test_envia_modelo_instrucoes_e_pergunta_e_devolve_o_texto(self):
        seen = {}

        def handler(request):
            seen["path"] = request.url.path
            seen["auth"] = request.headers["authorization"]
            seen["body"] = json.loads(request.content)
            return httpx.Response(200, json=RESPONSE)

        assert run(provider_with(handler).complete("oi", "seja breve")) == "Olá!"
        assert seen["path"] == "/v1/responses"
        assert seen["auth"] == "Bearer sk-test-segredo"
        assert seen["body"]["model"] == "gpt-6-luna"
        assert seen["body"]["instructions"] == "seja breve"
        assert seen["body"]["input"] == "oi"

    def test_sem_chave_nem_chama_a_api(self):
        def handler(request):
            raise AssertionError("não deveria chamar a API")

        with pytest.raises(LLMUnavailable):
            run(provider_with(handler, api_key="").complete("oi"))

    @pytest.mark.parametrize("status", [401, 429, 500])
    def test_erro_da_api_vira_indisponivel_sem_vazar_a_mensagem(self, status):
        provider = provider_with(lambda request: httpx.Response(status, json={"error": {"message": "sk-test-segredo inválida"}}))
        with pytest.raises(LLMUnavailable) as caught:
            run(provider.complete("oi"))
        assert "sk-test" not in str(caught.value)


class FakeProvider:
    def __init__(self):
        self.calls = []

    async def complete(self, prompt, instructions=None):
        self.calls.append((prompt, instructions))
        return "resposta"


class TestService:
    def test_valida_e_manda_a_pergunta_com_as_instrucoes(self):
        provider = FakeProvider()
        assert run(LLMService(provider).ask("  qual o prazo?  ")) == "resposta"
        assert provider.calls == [("qual o prazo?", LLMService.INSTRUCTIONS)]

    @pytest.mark.parametrize("prompt", ["", "   ", None, "x" * (MAX_PROMPT_CHARS + 1)])
    def test_pergunta_invalida_nao_chega_no_provider(self, prompt):
        provider = FakeProvider()
        with pytest.raises(ValueError):
            run(LLMService(provider).ask(prompt))
        assert provider.calls == []
