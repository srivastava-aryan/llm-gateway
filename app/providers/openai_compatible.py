import httpx

from .base import Provider, ProviderError


class OpenAICompatibleProvider(Provider):
    def __init__(self, base_url: str, api_key: str = "", transport=None):
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self.client = httpx.AsyncClient(base_url=base_url, headers=headers,
                                        timeout=60, transport=transport)

    async def complete(self, payload: dict) -> dict:
        try:
            res = await self.client.post("/chat/completions", json=payload)
        except httpx.HTTPError as exc:
            raise ProviderError(f"Upstream unreachable: {type(exc).__name__}") from exc
        if res.status_code >= 400:
            raise ProviderError(res.text, res.status_code)
        return res.json()

    async def stream(self, payload: dict):
        try:
            async with self.client.stream("POST", "/chat/completions", json=payload) as res:
                if res.status_code >= 400:
                    await res.aread()
                    raise ProviderError(res.text, res.status_code)
                async for line in res.aiter_lines():
                    if line.startswith("data:"):
                        yield f"{line}\n\n"
        except httpx.HTTPError as exc:
            raise ProviderError(f"Upstream failed: {type(exc).__name__}") from exc
