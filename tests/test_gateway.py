import httpx
import pytest
from fastapi.testclient import TestClient

from app import router
from app.main import app
from app.providers.openai_compatible import OpenAICompatibleProvider

client = TestClient(app)
MESSAGES = [{"role": "user", "content": "hi"}]


@pytest.fixture(autouse=True)
def auth(monkeypatch):
    monkeypatch.setenv("ADMIN_KEY", "test-admin")
    client.headers["Authorization"] = f"Bearer {new_key()}"


def new_key(**limits):
    res = client.post("/admin/keys", json=limits,
                      headers={"Authorization": "Bearer test-admin"})
    return res.json()["key"]


def use_key(**limits):
    client.headers["Authorization"] = f"Bearer {new_key(**limits)}"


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


def test_bad_key():
    client.headers["Authorization"] = "Bearer wrong"
    assert post("mock/test").status_code == 401


def test_bad_admin_key():
    res = client.post("/admin/keys", json={}, headers={"Authorization": "Bearer no"})
    assert res.status_code == 401


def test_rate_limit(monkeypatch):
    monkeypatch.setattr("app.store.time.time", lambda: 1000.0)
    use_key(rpm=1)
    assert post("mock/test").status_code == 200
    assert post("mock/test").status_code == 429


@pytest.mark.parametrize("stream", [False, True])
def test_token_budget(stream):
    use_key(token_budget=10)
    assert post("mock/test", stream).status_code == 200
    assert post("mock/test", stream).status_code == 429
