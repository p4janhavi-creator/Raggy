from app.core.errors import ProviderError
from app.providers.embeddings.base import Embedder


class LocalEmbedder(Embedder):
    """sentence-transformers in-process. The model loads on first use, so importing the app
    (and every test) stays fast. Needs `pip install -r requirements-local.txt`."""

    def __init__(self, model_name: str, dim: int):
        self.model_name, self.dim = model_name, dim
        self.name = f"local:{model_name}"
        self._model = None

    def _load(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as e:
                raise ProviderError(
                    "sentence-transformers is not installed. Run "
                    "`pip install -r requirements-local.txt` or set EMBEDDING_PROVIDER=hf_api."
                ) from e
            try:
                self._model = SentenceTransformer(self.model_name)
            except Exception as e:  # download / disk / bad model name
                raise ProviderError(f"Could not load embedding model {self.model_name}: {e}") from e
        return self._model

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        try:
            vectors = self._load().encode(texts, normalize_embeddings=True).tolist()
        except ProviderError:
            raise
        except Exception as e:
            raise ProviderError(f"Local embedding failed: {e}") from e
        return self._finish(vectors, len(texts))
