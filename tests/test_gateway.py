import httpx
from fastapi.testclient import TestClient

from app import router
from app.main import app
from app.providers.openai_compatible import OpenAICompatibleProvider

client = TestClient(app)
MESSAGES = [{"role": "user", "content": "hi"}]


def post(model, stream=False):
    return client.post("/v1/chat/completions",
                       json={"model": model, "messages": MESSAGES, "stream": stream})


def test_complete():
    res = post("mock/test")
    assert res.json()["choices"][0]["message"]["content"] == "Hello from mock"


def test_stream():
    res = post("mock/test", stream=True)
    assert res.text.endswith("data: [DONE]\n\n")


def test_unknown_model():
    assert post("nope").status_code == 400


def test_upstream_error_keeps_status(monkeypatch):
    transport = httpx.MockTransport(lambda _: httpx.Response(429, text="slow down"))
    fake = OpenAICompatibleProvider("http://fake", transport=transport)
    monkeypatch.setitem(router.PROVIDERS, "openai", fake)
    assert post("openai/x").status_code == 429
    assert post("openai/x", stream=True).status_code == 429
