from unittest.mock import Mock

import pytest

import commands
from llm_api import ChatError


def test_local_commands(monkeypatch, capsys):
    client = Mock()
    client.complete.side_effect = [ChatError("Сбой"), "Раз", "Два"]
    monkeypatch.setattr(commands.ChatClient, "from_env", lambda: client)
    lines = iter(
        [
            "  ",
            "/unknown",
            "/exit extra",
            "Вопрос",
            "Повтор",
            "/clear",
            "Дальше",
            "/exit",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda prompt: next(lines))
    assert commands.process_command("chat")
    assert client.complete.call_count == 3
    assert len(client.complete.call_args.args[0]) == 2
    output = capsys.readouterr().out
    assert "Сбой" in output and "Два" in output and "очищена" in output


def test_missing_key(monkeypatch, capsys):
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setenv("LLM_MODEL", "test")
    monkeypatch.setenv("LLM_BASE_URL", "https://example.test")
    assert commands.process_command("chat")
    assert "LLM_API_KEY" in capsys.readouterr().out
    assert commands.process_command("list")


@pytest.mark.parametrize(
    "command",
    [
        "unknown",
        "exit now",
        "chat test",
        "add test",
        "topic",
        "done x",
        "list x",
        "help x",
    ],
)
def test_invalid_command(command, capsys):
    assert commands.process_command(command)
    assert capsys.readouterr().out.strip()
