import json

from .base import Provider


class MockProvider(Provider):
    async def complete(self, payload: dict) -> dict:
        message = {"role": "assistant", "content": "Hello from mock"}
        return {"object": "chat.completion", "model": payload["model"],
                "choices": [{"index": 0, "message": message, "finish_reason": "stop"}]}

    async def stream(self, payload: dict):
        for word in ["Hello ", "from ", "mock"]:
            chunk = {"object": "chat.completion.chunk", "model": payload["model"],
                     "choices": [{"index": 0, "delta": {"content": word}}]}
            yield f"data: {json.dumps(chunk)}\n\n"
        yield "data: [DONE]\n\n"
