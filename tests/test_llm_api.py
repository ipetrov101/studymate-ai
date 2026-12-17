import json

import httpx
import pytest

import llm_api
from llm_api import ChatClient, ChatError

BASE = "https://example.test/v1"


def test_request(monkeypatch, tmp_path):
    path = tmp_path / ".env"
    path.write_text(f"LLM_BASE_URL={BASE}/\nLLM_MODEL=default\nLLM_API_KEY=test")
    monkeypatch.setattr(llm_api, "ENV_FILE", path)
    for name in ("LLM_BASE_URL", "LLM_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LLM_MODEL", "selected")
    messages = [{"role": "user", "content": "Циклы"}]

    def respond(request):
        assert request.method == "POST"
        assert request.url == BASE + "/chat/completions"
        assert request.headers["authorization"] == "Bearer test"
        assert request.extensions["timeout"]["read"] == 30
        assert json.loads(request.content) == {
            "model": "selected",
            "messages": messages,
        }
        return httpx.Response(
            200, json={"choices": [{"message": {"content": " Пример "}}]}
        )

    client = ChatClient.from_env()
    client.transport = httpx.MockTransport(respond)
    assert client.complete(messages) == "Пример"


@pytest.mark.parametrize("name", ["LLM_MODEL", "LLM_BASE_URL", "LLM_API_KEY"])
def test_missing_setting(name, monkeypatch, tmp_path):
    monkeypatch.setattr(llm_api, "ENV_FILE", tmp_path / "absent")
    for setting in ("LLM_MODEL", "LLM_BASE_URL", "LLM_API_KEY"):
        monkeypatch.setenv(setting, "test")
    monkeypatch.delenv(name)
    with pytest.raises(ChatError, match=name):
        ChatClient.from_env()


@pytest.mark.parametrize(
    "url,key",
    [("http://example.test", "test"), ("https://x:bad", "test"), (BASE, "ключ")],
)
def test_bad_configuration(url, key):
    with pytest.raises(ChatError):
        ChatClient(url, "model", key)


@pytest.mark.parametrize(
    "data",
    [b"invalid", b"{}", b'{"choices": []}', b'{"choices":null}']
    + [
        json.dumps({"choices": [{"message": {"content": value}}]}).encode()
        for value in ("  ", None, 42)
    ],
)
def test_bad_response(data):
    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=data))
    with pytest.raises(ChatError):
        ChatClient(BASE, "model", "test", transport).complete([])


def test_unreadable_settings(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_bytes(b"\xff")
    monkeypatch.setattr(llm_api, "ENV_FILE", path)
    with pytest.raises(ChatError, match="прочитать"):
        ChatClient.from_env()
