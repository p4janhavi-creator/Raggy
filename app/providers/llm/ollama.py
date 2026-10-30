import httpx

from app.core.errors import ProviderError
from app.providers.llm.base import LLMProvider


class OllamaProvider(LLMProvider):
    def __init__(self, base_url: str, model: str, timeout: float = 30.0,
                 temperature: float = 0.2, max_tokens: int = 700,
                 transport: httpx.AsyncBaseTransport | None = None):
        self.base_url, self.model = base_url.rstrip("/"), model
        self.timeout, self.temperature, self.max_tokens = timeout, temperature, max_tokens
        self.name = f"ollama:{model}"
        self._transport = transport  # tests inject a mock transport

    async def generate(self, system: str, prompt: str) -> str:
        payload = {
            "model": self.model,
            "stream": False,
            "options": {"temperature": self.temperature, "num_predict": self.max_tokens},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout, transport=self._transport) as client:
                r = await client.post(f"{self.base_url}/api/chat", json=payload)
                r.raise_for_status()
                return r.json()["message"]["content"]
        except (httpx.HTTPError, KeyError, ValueError, TypeError) as e:
            raise ProviderError(f"Ollama call failed: {e.__class__.__name__}") from e
