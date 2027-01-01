import json

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict

from .auth import admin, require_key
from .providers.base import ProviderError
from .router import resolve
from .store import store

app = FastAPI(title="LLM Gateway")
app.include_router(admin)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="allow")
    model: str
    messages: list[dict]
    stream: bool = False


async def record(key_hash: str, response: dict):
    usage = response.get("usage") or {}
    if tokens := usage.get("total_tokens"):
        await store.add_used(key_hash, tokens)


async def record_chunk(key_hash: str, line: str):
    data = line.removeprefix("data:").strip()
    if data and data != "[DONE]":
        await record(key_hash, json.loads(data))


@app.exception_handler(ProviderError)
async def provider_error(_: Request, exc: ProviderError):
    return JSONResponse({"error": {"message": str(exc)}}, status_code=exc.status)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/v1/chat/completions")
async def chat(body: ChatRequest, key_hash: str = Depends(require_key)):
    provider, upstream_model = resolve(body.model)
    payload = {**body.model_dump(), "model": upstream_model}
    if not body.stream:
        result = await provider.complete(payload)
        await record(key_hash, result)
        return result

    # Ask the provider to report token usage at the end of the stream
    payload["stream_options"] = {**(payload.get("stream_options") or {}),
                                 "include_usage": True}

    chunks = provider.stream(payload)
    # Pull the first chunk now so upstream errors still get a real status code
    first = await anext(chunks, None)

    async def relay():
        if first is None:
            return
        await record_chunk(key_hash, first)
        yield first
        try:
            async for chunk in chunks:
                await record_chunk(key_hash, chunk)
                yield chunk
        except ProviderError as exc:
            yield f"data: {json.dumps({'error': {'message': str(exc)}})}\n\n"

    return StreamingResponse(relay(), media_type="text/event-stream")
