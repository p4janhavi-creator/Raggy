from abc import ABC, abstractmethod


class LLMProvider(ABC):
    name: str = "unknown"  # provider:model, part of the explanation cache key

    @abstractmethod
    async def generate(self, system: str, prompt: str) -> str: ...
