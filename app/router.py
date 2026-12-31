import os

from .providers.base import Provider, ProviderError
from .providers.mock import MockProvider
from .providers.openai_compatible import OpenAICompatibleProvider

PROVIDERS: dict[str, Provider] = {
    "mock": MockProvider(),
    "ollama": OpenAICompatibleProvider(
        os.getenv("OLLAMA_URL", "http://localhost:11434/v1")),
    "openai": OpenAICompatibleProvider(
        "https://api.openai.com/v1", os.getenv("OPENAI_API_KEY", "")),
}


def resolve(model: str) -> tuple[Provider, str]:
    """'ollama/llama3.2' -> (ollama provider, 'llama3.2')"""
    name, _, upstream_model = model.partition("/")
    if name not in PROVIDERS or not upstream_model:
        raise ProviderError(f"Unknown model '{model}'. Use provider/model.", 400)
    return PROVIDERS[name], upstream_model
