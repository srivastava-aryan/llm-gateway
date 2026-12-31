from abc import ABC, abstractmethod
from typing import AsyncIterator


class ProviderError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


class Provider(ABC):
    @abstractmethod
    async def complete(self, payload: dict) -> dict: ...

    @abstractmethod
    def stream(self, payload: dict) -> AsyncIterator[str]:
        """Yield server sent event lines in OpenAI format."""
