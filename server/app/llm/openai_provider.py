import asyncio
from urllib.parse import quote

import httpx

from .base import LLMAuthError, LLMError, LLMModelError, LLMQuotaError


def _classify(response: httpx.Response) -> LLMError | None:
    """Map provider status codes to errors the API can explain to the user. Never echoes the body."""
    code = response.status_code
    if code in (401, 403):
        return LLMAuthError("The API key was rejected or lacks permission")
    if code == 404:
        return LLMModelError("The model is not available")
    if code == 429 and "insufficient_quota" in response.text:
        return LLMQuotaError("The account has no remaining credit")
    return None


class OpenAIProvider:
    """OpenAI chat-completions provider. `base_url` also works with compatible endpoints."""

    name = "openai"

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str,
        timeout: float = 60.0,
        retries: int = 2,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        if not api_key:
            raise LLMError("OPENAI_API_KEY is not configured")
        self.model = model
        self._retries = retries
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            timeout=timeout,
            headers={"Authorization": f"Bearer {api_key}"},
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def check(self) -> None:
        """Cheap, free credential check: can this key see this model?"""
        try:
            response = await self._client.get(f"/models/{quote(self.model, safe='')}")
        except httpx.HTTPError as exc:
            raise LLMError(f"OpenAI request failed ({type(exc).__name__})") from None
        error = _classify(response)
        if error:
            raise error
        if response.status_code != 200:
            raise LLMError(f"OpenAI request failed (HTTP {response.status_code})")

    async def complete(self, system: str, user: str) -> str:
        payload = {
            "model": self.model,
            "temperature": 0.7,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        last: Exception | None = None
        for attempt in range(self._retries + 1):
            try:
                response = await self._client.post("/chat/completions", json=payload)
                if response.status_code == 400 and "temperature" in payload and "temperature" in response.text:
                    # Some models (e.g. reasoning models) only accept the default temperature.
                    payload.pop("temperature")
                    continue
                error = _classify(response)
                if error:
                    raise error
                if response.status_code in (429, 500, 502, 503, 504) and attempt < self._retries:
                    await asyncio.sleep(1.5 * (attempt + 1))
                    continue
                response.raise_for_status()
                return response.json()["choices"][0]["message"]["content"] or ""
            except LLMError:
                raise
            except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
                last = exc
                if attempt < self._retries and isinstance(exc, httpx.TransportError):
                    await asyncio.sleep(1.5 * (attempt + 1))
                    continue
                break
        # Never include the exception text: it can echo request details.
        raise LLMError(f"OpenAI request failed ({type(last).__name__})")
