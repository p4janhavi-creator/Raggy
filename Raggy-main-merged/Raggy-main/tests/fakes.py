"""Test doubles. No network, no models."""
import hashlib
import math
import re

from app.core.errors import ProviderError
from app.providers.embeddings.base import Embedder
from app.providers.llm.base import LLMProvider


class FakeLLM(LLMProvider):
    """`reply` is a string, a list of strings (one per call, last one repeats), or a callable
    (system, prompt) -> str. `error` makes every call raise ProviderError."""
    name = "fake:model"

    def __init__(self, reply="Looks like a good fit [1].", error: str | None = None):
        self.reply, self.error, self.calls = reply, error, []

    async def generate(self, system: str, prompt: str) -> str:
        self.calls.append(prompt)
        if self.error:
            raise ProviderError(self.error)
        if callable(self.reply):
            return self.reply(system, prompt)
        if isinstance(self.reply, list):
            return self.reply[min(len(self.calls) - 1, len(self.reply) - 1)]
        return self.reply


class HashEmbedder(Embedder):
    """Bag-of-words hashing: texts that share words get a higher cosine. Good enough to prove
    that use-case text reorders results, without downloading a model."""
    name = "fake:hash"

    def __init__(self, dim: int = 384, fail: bool = False):
        self.dim, self.fail, self.calls = dim, fail, 0

    def embed(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        if self.fail:
            raise ProviderError("embedder down")
        out = []
        for t in texts:
            v = [0.0] * self.dim
            for w in re.findall(r"[a-z0-9]+", t.lower()):
                v[int(hashlib.md5(w.encode()).hexdigest(), 16) % self.dim] += 1.0
            out.append(v)
        return self._finish(out, len(texts))


def cosine(a, b) -> float:
    return sum(x * y for x, y in zip(a, b)) / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))
