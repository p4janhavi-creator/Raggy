from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "Raggy AI Architect"
    ENV: str = "dev"
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]

    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/raggy"
    DB_POOL_SIZE: int = 3          # free Postgres tiers allow few connections
    DB_MAX_OVERFLOW: int = 2

    # --- LLM (explanations only; it never picks stacks) ---
    LLM_PROVIDER: Literal["ollama", "groq"] = "ollama"
    LLM_MODEL: str = "llama3.2"
    OLLAMA_URL: str = "http://localhost:11434"
    GROQ_API_KEY: str = ""
    LLM_TIMEOUT_SECONDS: float = 30.0
    LLM_TEMPERATURE: float = 0.2
    LLM_MAX_TOKENS: int = 700
    EXPLAIN_MAX_ATTEMPTS: int = 2          # initial try + retries when the grounding check fails
    LLM_MAX_CALLS_PER_MINUTE: int = 20     # global budget (Groq free tier is ~30 rpm); 0 = unlimited

    # --- Embeddings ---
    # local   = sentence-transformers in-process (pip install -r requirements-local.txt)
    # hf_api  = Hugging Face Inference API (light enough for free hosts)
    # none    = disable; use_case text is then ignored
    EMBEDDING_PROVIDER: Literal["local", "hf_api", "none"] = "local"
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    EMBEDDING_DIM: int = 384  # must match the model; the DB column is created with this size
    HF_API_TOKEN: str = ""
    HF_API_URL: str = "https://router.huggingface.co/hf-inference/models/{model}/pipeline/feature-extraction"
    EMBEDDING_TIMEOUT_SECONDS: float = 20.0
    # bge cosine similarities sit roughly in 0.6-1.0, so rescale (cos - floor) / (1 - floor)
    SIMILARITY_FLOOR: float = 0.5

    # --- Rate limiting (per client, in memory, per process) ---
    RATE_LIMIT_RECOMMEND_PER_MINUTE: int = 10   # 0 = unlimited
    RATE_LIMIT_GENERAL_PER_MINUTE: int = 120
    # Number of trusted reverse proxies in front of the app (Render = 1, local = 0).
    # With 0 the socket address is used and X-Forwarded-For is ignored (it can be spoofed).
    TRUSTED_PROXY_HOPS: int = 0

    # --- Cache (Postgres table) ---
    CACHE_ENABLED: bool = True
    EXPLANATION_CACHE_TTL_SECONDS: int = 7 * 24 * 3600
    EMBEDDING_CACHE_TTL_SECONDS: int = 30 * 24 * 3600

    @field_validator("DATABASE_URL")
    @classmethod
    def use_psycopg_driver(cls, v: str) -> str:
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v


settings = Settings()
