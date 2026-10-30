import httpx

from app.core.errors import ProviderError
from app.providers.llm.base import LLMProvider

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


class GroqProvider(LLMProvider):
    def __init__(self, api_key: str, model: str, timeout: float = 30.0,
                 temperature: float = 0.2, max_tokens: int = 700,
                 transport: httpx.AsyncBaseTransport | None = None):
        self.api_key, self.model = api_key, model
        self.timeout, self.temperature, self.max_tokens = timeout, temperature, max_tokens
        self.name = f"groq:{model}"
        self._transport = transport

    async def generate(self, system: str, prompt: str) -> str:
        if not self.api_key:
            raise ProviderError("GROQ_API_KEY is not set")
        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            async with httpx.AsyncClient(timeout=self.timeout, transport=self._transport) as client:
                r = await client.post(GROQ_URL, json=payload, headers=headers)
                r.raise_for_status()
                return r.json()["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as e:
            raise ProviderError(f"Groq returned HTTP {e.response.status_code}") from e
        except (httpx.HTTPError, KeyError, IndexError, ValueError, TypeError) as e:
            raise ProviderError(f"Groq call failed: {e.__class__.__name__}") from e
