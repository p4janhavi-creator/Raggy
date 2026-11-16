import httpx

from app.core.errors import ProviderError
from app.providers.embeddings.base import Embedder


class HFApiEmbedder(Embedder):
    """Hugging Face Inference API (feature-extraction). Small enough for a 512 MB free host."""

    def __init__(self, model_name: str, dim: int, token: str, url_template: str,
                 timeout: float = 20.0, transport: httpx.BaseTransport | None = None):
        self.model_name, self.dim, self.token, self.timeout = model_name, dim, token, timeout
        self.url = url_template.format(model=model_name)
        self.name = f"hf_api:{model_name}"
        self._transport = transport  # tests inject a mock transport

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if not self.token:
            raise ProviderError("HF_API_TOKEN is not set")
        headers = {"Authorization": f"Bearer {self.token}"}
        payload = {"inputs": texts, "options": {"wait_for_model": True}}
        try:
            with httpx.Client(timeout=self.timeout, transport=self._transport) as client:
                r = client.post(self.url, json=payload, headers=headers)
                r.raise_for_status()
                data = r.json()
        except (httpx.HTTPError, ValueError) as e:
            raise ProviderError(f"Hugging Face embedding call failed: {e.__class__.__name__}") from e
        if not (isinstance(data, list) and data and isinstance(data[0], list)
                and (not data[0] or isinstance(data[0][0], (int, float)))):
            raise ProviderError("Unexpected response shape from Hugging Face embedding API")
        return self._finish(data, len(texts))
