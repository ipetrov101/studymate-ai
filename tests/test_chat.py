import json

import httpx
import pytest

from chat import Chat, SYSTEM_PROMPT
from llm_api import ChatClient, ChatError


def session(requests, failure=None):
    def respond(request):
        requests.append(json.loads(request.content)["messages"])
        if failure and len(requests) == 2:
            if isinstance(failure, int):
                return httpx.Response(failure, json={})
            raise failure("offline")
        return httpx.Response(
            200, json={"choices": [{"message": {"content": "Ответ"}}]}
        )

    return Chat(
        ChatClient(
            "https://example.test", "model", "test", httpx.MockTransport(respond)
        )
    )


def test_dialog_and_clear():
    requests = []
    dialog = session(requests)
    with pytest.raises(ValueError):
        dialog.ask("  ")
    assert not requests
    assert dialog.ask(" Что такое range? ") == "Ответ"
    dialog.ask("Пример?")
    system = {"role": "system", "content": SYSTEM_PROMPT}
    first = {"role": "user", "content": "Что такое range?"}
    assert requests[0] == [system, first]
    assert requests[1] == [
        system,
        first,
        {"role": "assistant", "content": "Ответ"},
        {"role": "user", "content": "Пример?"},
    ]
    dialog.clear()
    dialog.ask("Списки")
    assert requests[2] == [system, {"role": "user", "content": "Списки"}]


def test_last_five_pairs():
    requests = []
    dialog = session(requests)
    for i in range(7):
        dialog.ask(str(i))
    assert requests[-1][0]["role"] == "system"
    assert [m["content"] for m in requests[-1][1:]] == [
        "1",
        "Ответ",
        "2",
        "Ответ",
        "3",
        "Ответ",
        "4",
        "Ответ",
        "5",
        "Ответ",
        "6",
    ]


@pytest.mark.parametrize(
    "failure", [httpx.ReadTimeout, httpx.ConnectError, 401, 429, 500, 200]
)
def test_history_survives_error(failure):
    requests = []
    dialog = session(requests, failure)
    dialog.ask("Циклы")
    with pytest.raises(ChatError):
        dialog.ask("Ошибка")
    dialog.ask("Подробнее")
    assert requests[2][:-1] == requests[1][:-1]
    assert len(requests[2]) == 4
