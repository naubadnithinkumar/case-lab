import json

import httpx
import pytest

from app.llm.base import LLMAuthError, LLMError, LLMModelError, LLMQuotaError
from app.llm.openai_provider import OpenAIProvider

KEY = "sk-test-" + "b" * 32


def provider(handler, model: str = "gpt-4o") -> OpenAIProvider:
    return OpenAIProvider(KEY, model, "https://api.openai.com/v1", retries=1, transport=httpx.MockTransport(handler))


def ok(text: str = '{"a": 1}') -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})


async def test_sends_key_and_model_and_returns_content():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return ok()

    p = provider(handler, "gpt-4.1")
    assert await p.complete("sys", "usr") == '{"a": 1}'
    assert seen["auth"] == f"Bearer {KEY}" and seen["body"]["model"] == "gpt-4.1"
    await p.aclose()


async def test_models_that_reject_temperature_are_retried_without_it():
    bodies = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        bodies.append(body)
        if "temperature" in body:
            return httpx.Response(400, json={"error": {"message": "Unsupported value: 'temperature'"}})
        return ok()

    p = provider(handler, "o4-mini")
    assert await p.complete("s", "u") == '{"a": 1}'
    assert "temperature" in bodies[0] and "temperature" not in bodies[1]


@pytest.mark.parametrize(
    ("response", "error"),
    [
        (httpx.Response(401, json={"error": {"message": f"Incorrect API key provided: {KEY}"}}), LLMAuthError),
        (httpx.Response(403, json={}), LLMAuthError),
        (httpx.Response(404, json={}), LLMModelError),
        (httpx.Response(429, json={"error": {"code": "insufficient_quota"}}), LLMQuotaError),
    ],
)
async def test_provider_errors_are_classified_and_never_echo_the_key(response, error):
    p = provider(lambda request: response)
    with pytest.raises(error) as raised:
        await p.complete("s", "u")
    assert KEY not in str(raised.value)


async def test_server_errors_are_retried_then_reported_generically(monkeypatch):
    calls = []

    async def no_sleep(_):
        return None

    monkeypatch.setattr("app.llm.openai_provider.asyncio.sleep", no_sleep)

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503, text="overloaded")

    with pytest.raises(LLMError) as raised:
        await provider(handler).complete("s", "u")
    assert len(calls) == 2 and not isinstance(raised.value, LLMAuthError)


async def test_check_uses_the_free_models_endpoint():
    paths = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.raw_path.decode())
        return httpx.Response(200, json={"id": "ft:gpt-4o:org::1"})

    await provider(handler, "ft:gpt-4o:org::1").check()
    assert paths == ["/v1/models/ft%3Agpt-4o%3Aorg%3A%3A1"]
    with pytest.raises(LLMAuthError):
        await provider(lambda request: httpx.Response(401, json={})).check()
    with pytest.raises(LLMModelError):
        await provider(lambda request: httpx.Response(404, json={})).check()
