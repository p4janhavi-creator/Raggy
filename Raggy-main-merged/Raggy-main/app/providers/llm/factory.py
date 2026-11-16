from app.core.config import settings
from app.providers.llm.base import LLMProvider


def get_llm() -> LLMProvider:
    common = dict(timeout=settings.LLM_TIMEOUT_SECONDS, temperature=settings.LLM_TEMPERATURE,
                  max_tokens=settings.LLM_MAX_TOKENS)
    if settings.LLM_PROVIDER == "ollama":
        from app.providers.llm.ollama import OllamaProvider
        return OllamaProvider(settings.OLLAMA_URL, settings.LLM_MODEL, **common)
    if settings.LLM_PROVIDER == "groq":
        from app.providers.llm.groq import GroqProvider
        return GroqProvider(settings.GROQ_API_KEY, settings.LLM_MODEL, **common)
    raise ValueError(f"Unknown LLM_PROVIDER: {settings.LLM_PROVIDER}")
