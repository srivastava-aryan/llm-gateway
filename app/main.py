import json

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict

from .providers.base import ProviderError
from .router import resolve

app = FastAPI(title="LLM Gateway")


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="allow")
    model: str
    messages: list[dict]
    stream: bool = False


@app.exception_handler(ProviderError)
async def provider_error(_: Request, exc: ProviderError):
    return JSONResponse({"error": {"message": str(exc)}}, status_code=exc.status)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/v1/chat/completions")
async def chat(body: ChatRequest):
    provider, upstream_model = resolve(body.model)
    payload = {**body.model_dump(), "model": upstream_model}
    if not body.stream:
        return await provider.complete(payload)

    chunks = provider.stream(payload)
    # Pull the first chunk now so upstream errors still get a real status code
    first = await anext(chunks, None)

    async def relay():
        if first is None:
            return
        yield first
        try:
            async for chunk in chunks:
                yield chunk
        except ProviderError as exc:
            yield f"data: {json.dumps({'error': {'message': str(exc)}})}\n\n"

    return StreamingResponse(relay(), media_type="text/event-stream")
