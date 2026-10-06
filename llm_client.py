"""LLM backends. AnthropicLLMClient is real; MockLLMClient only proves the harness runs."""
import json
import os
from abc import ABC, abstractmethod

DEFAULT_MODEL = os.environ.get("SPEC2V_MODEL", "claude-sonnet-5-5")


class LLMClient(ABC):
    @abstractmethod
    def complete(self, system: str, user: str) -> str: ...


class AnthropicLLMClient(LLMClient):
    def __init__(self, model: str = DEFAULT_MODEL, max_tokens: int = 1000):
        import anthropic  # imported lazily so the mock path needs no dependency
        self._client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
        self.model = model
        self.max_tokens = max_tokens

    def complete(self, system: str, user: str) -> str:
        resp = self._client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")


class MockLLMClient(LLMClient):
    """Crude keyword matcher. NOT a reasoning stand-in: never quote its accuracy."""

    def complete(self, system: str, user: str) -> str:
        text = user.lower()
        if "[127:" in text or "slice" in text or "byte order" in text:
            loc, conf = "UNCLEAR", 0.55
        elif "##0" in text:
            loc, conf = "ASSERTION", 0.7
        else:
            loc, conf = "CURRENT_SUBFUNCTION", 0.7
        return json.dumps({
            "predicted_location": loc,
            "confidence": conf,
            "observation": "(mock) keyword-based guess",
            "attempts": ["(mock) scanned for keywords"],
            "question": "(mock) n/a",
        })
