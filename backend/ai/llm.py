import httpx

from backend.utils.logging import get_logger

logger = get_logger(__name__)

_REQUEST_TIMEOUT_SECONDS = 25

_DEFAULT_MODELS = {
    "anthropic": "claude-haiku-5-5",
    "openai": "gpt-4o-mini",
    "groq": "llama-3.3-70b-versatile",
}

_OPENAI_COMPATIBLE_URLS = {
    "openai": "https://api.openai.com/v1/chat/completions",
    "groq": "https://api.groq.com/openai/v1/chat/completions",
}


def infer_provider(api_key: str) -> str:
    key = api_key.strip()
    if key.startswith("sk-ant-"):
        return "anthropic"
    if key.startswith("sk-"):
        return "openai"
    return "groq"


class LLMClient:
    def __init__(self, provider: str = "", api_key: str = "", model: str = ""):
        self.api_key = api_key.strip()
        self.provider = provider.lower().strip() or (infer_provider(self.api_key) if self.api_key else "")
        self.model = model or _DEFAULT_MODELS.get(self.provider, "")

    @property
    def is_configured(self) -> bool:
        return bool(self.provider and self.api_key)

    def complete(self, prompt: str, max_tokens: int = 1000) -> str:
        if not self.is_configured:
            raise RuntimeError("LLMClient.complete() called without a configured provider/key")

        if self.provider == "anthropic":
            return self._complete_anthropic(prompt, max_tokens)
        if self.provider in _OPENAI_COMPATIBLE_URLS:
            return self._complete_openai_compatible(prompt, max_tokens)
        raise ValueError(f"Unsupported LLM provider: {self.provider!r}")

    def _complete_anthropic(self, prompt: str, max_tokens: int) -> str:
        response = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": self.model,
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=_REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        data = response.json()
        return "".join(block.get("text", "") for block in data.get("content", []))

    def _complete_openai_compatible(self, prompt: str, max_tokens: int) -> str:
        response = httpx.post(
            _OPENAI_COMPATIBLE_URLS[self.provider],
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=_REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
