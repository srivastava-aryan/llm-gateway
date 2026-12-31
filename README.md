# LLM Gateway

One OpenAI style endpoint in front of multiple model providers.

## Run

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload

## Try it

    curl localhost:8000/v1/chat/completions -H 'Content-Type: application/json' \
      -d '{"model":"mock/test","messages":[{"role":"user","content":"hi"}]}'

Models are named `provider/model`: `mock/test`, `ollama/llama3.2`, or any OpenAI model after `openai/`.
Set `OPENAI_API_KEY` for OpenAI. There is no auth yet, so run it locally only.

## Test

    python -m pytest
