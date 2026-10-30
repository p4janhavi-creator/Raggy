from app.core.config import settings
from app.providers.embeddings.base import Embedder


def get_embedder() -> Embedder | None:
    """Returns None when EMBEDDING_PROVIDER=none (use-case text is then ignored)."""
    provider = settings.EMBEDDING_PROVIDER
    if provider == "none":
        return None
    if provider == "local":
        from app.providers.embeddings.local import LocalEmbedder
        return LocalEmbedder(settings.EMBEDDING_MODEL, settings.EMBEDDING_DIM)
    if provider == "hf_api":
        from app.providers.embeddings.hf_api import HFApiEmbedder
        return HFApiEmbedder(settings.EMBEDDING_MODEL, settings.EMBEDDING_DIM, settings.HF_API_TOKEN,
                             settings.HF_API_URL, settings.EMBEDDING_TIMEOUT_SECONDS)
    raise ValueError(f"Unknown EMBEDDING_PROVIDER: {provider}")
