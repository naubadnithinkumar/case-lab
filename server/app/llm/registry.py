import re
from collections.abc import AsyncIterator
from dataclasses import dataclass
from functools import lru_cache

from fastapi import Depends, Header, HTTPException

from ..config import Settings, get_settings
from .base import LLMError, LLMProvider
from .fake import FakeProvider
from .openai_provider import OpenAIProvider

# A user-supplied key is only ever sent to OpenAI's own endpoint, never to a URL chosen by the client.
BYO_BASE_URL = "https://api.openai.com/v1"
_KEY_RE = re.compile(r"^[\x21-\x7e]{20,300}$")
_MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,79}$")


def build_provider(settings: Settings) -> LLMProvider:
    """Select the provider named by LLM_PROVIDER. Add new providers here."""
    name = settings.llm_provider.lower()
    if name == "openai":
        return OpenAIProvider(
            settings.openai_api_key, settings.openai_model, settings.openai_base_url, settings.llm_timeout_seconds
        )
    if name == "fake":
        return FakeProvider()
    raise LLMError(f"Unknown LLM_PROVIDER '{settings.llm_provider}'")


@lru_cache
def _cached(provider: str, model: str, base_url: str) -> LLMProvider:
    return build_provider(get_settings())


class _Unavailable:
    """Stands in for a misconfigured server default so users with their own key can still work."""

    name = "unavailable"

    def __init__(self, reason: str):
        self._reason = reason

    async def complete(self, system: str, user: str) -> str:
        raise LLMError(self._reason)


def get_llm() -> LLMProvider:
    """FastAPI dependency; override in tests."""
    s = get_settings()
    try:
        return _cached(s.llm_provider, s.openai_model, s.openai_base_url)
    except LLMError as exc:
        return _Unavailable(str(exc))


def default_model_label(settings: Settings) -> str:
    return settings.openai_model if settings.llm_provider.lower() == "openai" else settings.llm_provider


def default_available(settings: Settings) -> bool:
    provider = settings.llm_provider.lower()
    return provider == "fake" or (provider == "openai" and bool(settings.openai_api_key))


@dataclass
class LLMChoice:
    provider: LLMProvider
    byo: bool  # True when the caller supplied their own key (they pay; our daily quota does not apply)
    model: str


def make_byo_provider(api_key: str, model: str, timeout: float) -> OpenAIProvider:
    return OpenAIProvider(api_key, model, BYO_BASE_URL, timeout)


def read_byo(api_key: str | None, model: str | None, settings: Settings) -> tuple[str, str] | None:
    """Validate user-supplied credentials. Returns (key, model) or None when no key was sent.
    A model without a key is ignored so a user cannot pick an expensive model on our key."""
    if not api_key or not api_key.strip():
        return None
    api_key = api_key.strip()
    if not _KEY_RE.match(api_key):
        raise HTTPException(422, "That API key doesn't look valid. Paste the full key without spaces.")
    model = (model or "").strip() or settings.openai_model
    if not _MODEL_RE.match(model):
        raise HTTPException(422, "That model name doesn't look valid.")
    return api_key, model


async def get_llm_choice(
    default: LLMProvider = Depends(get_llm),
    settings: Settings = Depends(get_settings),
    x_llm_key: str | None = Header(default=None),
    x_llm_model: str | None = Header(default=None),
) -> AsyncIterator[LLMChoice]:
    """Use the caller's own OpenAI key and model when sent, otherwise the server default."""
    byo = read_byo(x_llm_key, x_llm_model, settings)
    if byo is None:
        yield LLMChoice(default, False, default_model_label(settings))
        return
    provider = make_byo_provider(byo[0], byo[1], settings.llm_timeout_seconds)
    try:
        yield LLMChoice(provider, True, byo[1])
    finally:
        await provider.aclose()
