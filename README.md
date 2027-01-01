# LLM Gateway

One OpenAI style endpoint in front of multiple model providers.

## Run

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload

## Redis

    docker compose up -d
    export REDIS_URL=redis://localhost:6379 ADMIN_KEY=choose-a-long-secret

Without `REDIS_URL`, keys and counters live in memory and reset on restart.

## Try it

    curl -X POST localhost:8000/admin/keys -H "Authorization: Bearer $ADMIN_KEY" \
      -H 'Content-Type: application/json' -d '{"rpm":5,"token_budget":1000}'

    curl localhost:8000/v1/chat/completions -H "Authorization: Bearer <your gw key>" \
      -H 'Content-Type: application/json' \
      -d '{"model":"mock/test","messages":[{"role":"user","content":"hi"}]}'

Models are named `provider/model`: `mock/test`, `ollama/llama3.2`, or any OpenAI model after `openai/`.
Set `OPENAI_API_KEY` for OpenAI. 
## Known limits

Token counts arrive after the response, so a key can overshoot its budget, more so with concurrent requests.
A stream that disconnects early may not be counted.

## Test

    python -m pytest
