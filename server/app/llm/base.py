"""Provider-agnostic LLM interface.

A provider only needs to turn (system, user) prompts into raw text. JSON parsing,
validation and repair live above this layer so every provider behaves the same.
"""

import json
import re
from typing import Protocol


class LLMError(Exception):
    """The provider failed (network, auth, rate limit, malformed envelope)."""


class LLMAuthError(LLMError):
    """The provider rejected the API key."""


class LLMModelError(LLMError):
    """The model does not exist or the key cannot use it."""


class LLMQuotaError(LLMError):
    """The account behind the key is out of credit or rate limited."""


class LLMProvider(Protocol):
    name: str

    async def complete(self, system: str, user: str) -> str: ...


_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def extract_json(text: str) -> dict:
    """Tolerant JSON object extraction: handles code fences and surrounding prose."""
    cleaned = _FENCE.sub("", text.strip())
    for candidate in (cleaned, cleaned[cleaned.find("{") : cleaned.rfind("}") + 1]):
        try:
            value = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    raise ValueError("Response did not contain a JSON object")
